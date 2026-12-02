"""Root-only, campaign-scoped CUDA uprobes. No credential storage or global config changes."""
from pathlib import Path
import json,os,time,subprocess,signal,traceback,re
ROOT=Path(__file__).resolve().parents[1];J=ROOT/'trace-jobs'
assert os.geteuid()==0
active={}
def write(p,d):
 p.write_text(json.dumps(d,indent=2));os.chmod(p,0o644)
def discover(uid):
 assert re.fullmatch('[a-f0-9-]{36}',uid)
 for proc in Path('/proc').iterdir():
  if not proc.name.isdigit():continue
  try:
   cg=(proc/'cgroup').read_text()
   if uid not in cg and uid.replace('-','_') not in cg:continue
   maps=(proc/'maps').read_text();libs=[line.split()[-1] for line in maps.splitlines() if '/libcudart.so' in line]
   if libs:
    path=proc/'root'/libs[0].lstrip('/');return int(proc.name),str(path),cg.strip().split('::',1)[1]
  except (OSError,ProcessLookupError):pass
 raise RuntimeError('No cudart mapping in selected experiment Pod '+uid)
def start(job,p):
 pid,lib,cg=discover(job['pod_uid']);group=job['group'];assert group in ['P0','P-bulk','F-SHM']
 filt='cgroup == cgroupid("/sys/fs/cgroup'+cg+'")'
 code='BEGIN { printf("READY\\n"); }\n'
 code+=f'uprobe:{lib}:cudaMemcpy /{filt}/ {{ @s[tid]=nsecs; @n[tid]=arg2; @k[tid]=arg3; }}\n'
 code+=f'uretprobe:{lib}:cudaMemcpy /@s[tid]/ {{ printf("COPY,%d,%d,%llu,%llu,%llu,%llu,%d\\n",pid,tid,@k[tid],@n[tid],@s[tid],nsecs,retval); delete(@s[tid]);delete(@n[tid]);delete(@k[tid]); }}\n'
 code+=f'uprobe:{lib}:cudaDeviceSynchronize /{filt}/ {{ @sync[tid]=nsecs; }}\n'
 code+=f'uretprobe:{lib}:cudaDeviceSynchronize /@sync[tid]/ {{ printf("SYNC,%d,%d,0,0,%llu,%llu,%d\\n",pid,tid,@sync[tid],nsecs,retval);delete(@sync[tid]); }}\n'
 if group!='F-SHM':
  exe=f'/proc/{pid}/root/opt/vmweave/bin/vmweave-shm-session-worker'
  code+=f'uprobe:{exe}:vmweave_cuda_dispatch /{filt}/ {{ if (*(uint32*)(arg1+40)==0x1012) {{ @dispatch[tid]=nsecs; }} }}\n'
  code+=f'uretprobe:{exe}:vmweave_cuda_dispatch /@dispatch[tid]/ {{ printf("DISPATCH,%d,%d,0,0,%llu,%llu,%d\\n",pid,tid,@dispatch[tid],nsecs,retval);delete(@dispatch[tid]); }}\n'
 else:
  exe=f'/proc/{pid}/root/opt/flyt-test/cricket-rpc-server'
  code+=f'uprobe:{exe}:cuda_memcpy_ivshmem_1_svc /{filt}/ {{ @handler[tid]=nsecs; }}\n'
  code+=f'uretprobe:{exe}:cuda_memcpy_ivshmem_1_svc /@handler[tid]/ {{ printf("HANDLER,%d,%d,0,0,%llu,%llu,%d\\n",pid,tid,@handler[tid],nsecs,retval);delete(@handler[tid]); }}\n'
 code+='END { clear(@s);clear(@n);clear(@k);clear(@sync);'+('clear(@dispatch);' if group!='F-SHM' else 'clear(@handler);')+' }\n'
 script=p.with_suffix('.bt');script.write_text(code);os.chmod(script,0o644)
 out=p.with_suffix('.out');err=p.with_suffix('.err');fo=out.open('w');fe=err.open('w');os.chmod(out,0o644);os.chmod(err,0o644)
 q=subprocess.Popen(['bpftrace','-q',str(script)],stdout=fo,stderr=fe,env={**os.environ,'BPFTRACE_PERF_RB_PAGES':'256'})
 active[p.stem]=(q,fo,fe)
 for _ in range(200):
  if 'READY' in out.read_text():break
  if q.poll() is not None:raise RuntimeError(err.read_text())
  time.sleep(.1)
 else:raise TimeoutError('bpftrace startup')
 write(p.with_suffix('.ready.json'),{'pid':pid,'library':lib,'cgroup':cg,'bpftrace_pid':q.pid,'group':group,'status':'ready'})
while not (J/'SHUTDOWN').exists():
 for p in sorted(J.glob('*.job.json')):
  key=p.stem
  if p.with_suffix('.ready.json').exists() or p.with_suffix('.failure.json').exists():continue
  try:start(json.loads(p.read_text()),p)
  except Exception as e:write(p.with_suffix('.failure.json'),{'error':str(e),'traceback':traceback.format_exc()})
 for key,(q,fo,fe) in list(active.items()):
  p=J/(key+'.json')
  if p.with_suffix('.stop').exists():
   q.send_signal(signal.SIGINT)
   try:rc=q.wait(timeout=20)
   except subprocess.TimeoutExpired:q.terminate();rc=q.wait(timeout=10)
   fo.close();fe.close();write(p.with_suffix('.done.json'),{'returncode':rc});del active[key]
 time.sleep(.1)
for q,fo,fe in active.values():q.send_signal(signal.SIGINT);q.wait(timeout=20);fo.close();fe.close()
