"""Interactive allocation validation, with separate logical/physical observations."""
import pathlib,subprocess,json,time,select,urllib.request
from record import ROOT
M=1048576
METRICS='http://10.97.206.19:31992/metrics' # resolved from current Service discovery
class Session:
 def __init__(self,c,out):
  self.c=c;self.out=pathlib.Path(out);self.out.mkdir(parents=True,exist_ok=False);self.err=(self.out/'stderr.txt').open('w');self.log=(self.out/'events.jsonl').open('w');self.seq=0
  command='sudo timeout -k 5 600 env VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_MIRROR_DEVICE_VA=1 VMWEAVE_KERNEL_BATCH=0 LD_LIBRARY_PATH=/opt/vmweave/lib /tmp/thesis-guest/vram-probe'
  self.p=subprocess.Popen(c['ssh']+[command],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.err,text=True,bufsize=1);self.command=command
  (self.out/'context.json').write_text(json.dumps({'identity':c,'command':command,'observer_clock':'host monotonic_ns','started_ns':time.monotonic_ns()},indent=2));self.initial=self.read();(self.out/'initial.json').write_text(json.dumps(self.initial,indent=2))
 def read(self):
  if not select.select([self.p.stdout],[],[],60)[0]:raise TimeoutError('allocation probe response')
  line=self.p.stdout.readline()
  if not line:raise RuntimeError('allocation probe EOF '+str(self.p.poll()))
  return json.loads(line)
 def observe(self):
  t=time.monotonic_ns();r={}
  for key,cmd in [('gpu',['nvidia-smi','-i','3','--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader,nounits']),('processes',['nvidia-smi','-i','3','--query-compute-apps=pid,process_name,used_gpu_memory','--format=csv,noheader,nounits'])]:
   p=subprocess.run(cmd,capture_output=True,text=True,timeout=10);r[key]={'stdout':p.stdout,'stderr':p.stderr,'rc':p.returncode}
  r['pid_cgroups']={}
  for line in r['processes']['stdout'].splitlines():
   pid=line.split(',')[0].strip()
   if not pid.isdigit():continue
   try:r['pid_cgroups'][pid]={'cgroup':(pathlib.Path('/proc')/pid/'cgroup').read_text()}
   except OSError as exc:r['pid_cgroups'][pid]={'error':str(exc)}
  try:
   s=urllib.request.urlopen(METRICS,timeout=5).read().decode();r['hami']=[x for x in s.splitlines() if 'pod="thesis-1130-' in x]
  except Exception as e:r['hami_error']=str(e)
  r.update(start_ns=t,end_ns=time.monotonic_ns());return r
 def cmd(self,cmd,label,observe=True):
  t=time.monotonic_ns();self.p.stdin.write(cmd+'\n');self.p.stdin.flush();response=self.read();end=time.monotonic_ns();row={'seq':self.seq,'label':label,'command':cmd,'start_ns':t,'end_ns':end,'response':response};self.seq+=1
  if observe:row['observation']=self.observe()
  self.log.write(json.dumps(row)+'\n');self.log.flush();return response
 def finish(self):
  self.cmd('quit','quit');self.p.stdin.close();rc=self.p.wait(timeout=20);self.log.close();self.err.close();(self.out/'exit.json').write_text(json.dumps({'returncode':rc,'ended_ns':time.monotonic_ns()}));return rc
 def boundary(self):
  results=[]
  def step(cmd,label,expected=None):
   r=self.cmd(cmd,label);r=dict(r,label=label,expected_rc=expected);results.append(r)
   if r['verify_rc']!=0:raise RuntimeError('GPU content verification failed')
   return r
  r=step('load','load',0);q=r['total'];step('alloc '+str(q+M)+' 1','larger_than_entire_quota',2)
  r=step('info','baseline',0);large=max(M,r['free']-32*M);step('alloc '+str(large)+' 1','below_boundary_large',0)
  step('alloc '+str(64*M)+' 1','cross_boundary_large',2);step('alloc '+str(M)+' 128','small_cumulative_until_oom',2)
  r=step('info','residual_capacity',0)
  if r['free']>0:step('alloc '+str(r['free'])+' 1','exact_remaining_bytes',0)
  step('alloc 1 1','one_byte_beyond',2);step('free 0','partial_free',0);step('alloc '+str(large)+' 1','reuse_large',0);step('check','verify_all_live',0);step('clear','clear',0);step('alloc '+str(16*M)+' 2','reuse_after_clear',0);step('check','verify_reused',0);step('clear','final_clear',0)
  good=all(x['rc']==x['expected_rc'] and x['verify_rc']==0 and x['info_rc']==0 for x in results if x['expected_rc'] is not None)
  (self.out/'validation.json').write_text(json.dumps({'passed':good,'results':results,'rule':'Expected OOM rc=2; other operations rc=0; content verification and info must succeed. Logical quota only.'},indent=2));return good
