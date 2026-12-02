import json,subprocess,hashlib,re,shlex,time
from record import ROOT,run
ENV='VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_MIRROR_DEVICE_VA=1 VMWEAVE_KERNEL_BATCH={batch} VMWEAVE_BULK_COPY={bulk} VMWEAVE_BULK_DIRECT=0 VMWEAVE_METRICS=0 LD_LIBRARY_PATH=/opt/vmweave/lib:/tmp/thesis-guest'
def measure(c,group,kind,size,n,warm,out,trace=False,profile=False):
 out.mkdir(parents=True,exist_ok=False);folder='/tmp/flyt-test' if group=='F-SHM' else '/tmp/thesis-guest';remote=folder+'/'+out.name
 subprocess.run(c['ssh']+['mkdir -p '+shlex.quote(remote)],check=True)
 if group=='F-SHM':
  from reset_f_client import reset
  reset(c,out)
 env='-u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test' if group=='F-SHM' else ENV.format(batch=int(group=='P-batch'),bulk=int(group=='P-bulk'))
 if profile and group!='F-SHM':env+=' LD_PRELOAD=/tmp/thesis-guest/client-stage.so VMW_STAGE_FILE='+remote+'/client.csv'
 module=folder+('/sequence-v2.cubin' if group=='F-SHM' else '/sequence-v2.ptx')
 lib=folder+'/cricket-client.so' if group=='F-SHM' else '/opt/vmweave/lib/libvmweave_guest.so'
 tracer=('strace -f -qq -ttt -T -yy -s 96 -xx -e trace=connect,sendto,recvfrom,sendmsg,recvmsg,read,write,writev,memfd_create,mmap -o '+remote+'/path-trace.txt ') if trace else ''
 command=c['ssh']+['sudo timeout -k 5 240 env '+env+' '+tracer+folder+'/comm-probe '+shlex.quote(lib)+' '+group+' '+kind+' '+str(size)+' '+str(n)+' '+str(warm)+' '+module+' '+remote+' 20261201']
 p,rc=run(out.name,command,timeout=270)
 cp=subprocess.run(c['scp']+['ubuntu@'+c['ip']+':'+remote+'/*.u64',str(out)],capture_output=True,text=True,timeout=60)
 if trace:subprocess.run(c['scp']+['ubuntu@'+c['ip']+':'+remote+'/path-trace.txt',str(out)],capture_output=True,text=True,timeout=60)
 if profile and group!='F-SHM':
  time.sleep(.3)
  subprocess.run(c['ssh']+['sudo chmod 644 /tmp/vmw-stage-broker-*.json'],check=True)
  subprocess.run(c['scp']+['ubuntu@'+c['ip']+':/tmp/vmw-stage-broker-*.json',str(out)],check=True)
  subprocess.run(c['scp']+['ubuntu@'+c['ip']+':'+remote+'/client.csv',str(out)],check=True)
 rows=[]
 for line in (p/'stdout.txt').read_text().splitlines():
  if line.startswith('{'):
   try: rows.append(json.loads(line))
   except json.JSONDecodeError:pass
 result=next((x for x in rows if x.get('event')=='RESULT'),None);path=next((x for x in rows if x.get('event')=='PATH_STATE'),None)
 counters=re.findall(r'kernel-batch packets=(\d+) submitted=(\d+) terminal_error=(\d+)',(p/'stderr.txt').read_text())
 valid=rc==0 and 'Error receiving mapping region' not in (p/'stdout.txt').read_text() and cp.returncode==0 and result is not None and result['correct'] and (out/'complete.u64').stat().st_size==8*n
 if valid and kind=='A':valid=(result['F_API_calls_delta']==n if group=='F-SHM' else result['P_wire_calls_after']-result['P_wire_calls_before']>=n)
 if valid and group=='P-batch':valid=bool(counters) and int(counters[-1][1])==result['logical_launches'] and int(counters[-1][2])==0
 if valid and group in ['P0','P-bulk'] and kind in ['H2D','D2H']:
  valid=bool(path) and (path['memfd_mappings']>0)==(group=='P-bulk' and size>=1048576)
 meta={'group':group,'experiment':'A' if kind=='A' else 'B' if kind=='B' else 'C','kind':kind,'size_or_K':size,'operations':n,'warm_seconds':warm,'detailed_trace':trace,'valid':valid,'returncode':rc,'copy_returncode':cp.returncode,'run_id':p.name,'events':rows,'batch_counters':counters,'identity':c,'binary_sha256':hashlib.sha256((ROOT/'build/guest/comm-probe').read_bytes()).hexdigest(),'profile_enabled':profile,'note':'Stage profiling is a separate condition; profile durations include instrumentation. Original C64 probe and runtime executable hashes are retained.'}
 (out/'result.json').write_text(json.dumps(meta,indent=2));print(json.dumps({'cell':out.name,'valid':valid,'run_id':p.name}),flush=True);return meta
