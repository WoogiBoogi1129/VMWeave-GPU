import json,subprocess,time,threading,queue
from record import ROOT
from vm_lifecycle import halt,snapshot
def active_stop(c,block,stage,protocol_hash=None):
 out=ROOT/'raw'/f'{stage}-E5a-active-b{block:02d}';out.mkdir();cmd=c['ssh']+['sudo env VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_KERNEL_BATCH=0 LD_LIBRARY_PATH=/opt/vmweave/lib /tmp/thesis-guest/activity-probe 23 180']
 q=queue.Queue();events=[];f=(out/'stdout.txt').open('w');e=(out/'stderr.txt').open('w');p=subprocess.Popen(cmd,stdout=subprocess.PIPE,stderr=e,text=True,bufsize=1)
 def read():
  for line in p.stdout:
   t=time.monotonic_ns();f.write(line);f.flush();events.append({'host_received_ns':t,'line':line});q.put(line)
  q.put('EOF')
 thread=threading.Thread(target=read);thread.start()
 deadline=time.monotonic()+45
 while True:
  line=q.get(timeout=max(.1,deadline-time.monotonic()))
  if line.startswith('PROGRESS'):break
  if line=='EOF' or time.monotonic()>deadline:raise RuntimeError('No validated active GPU progress')
 before=snapshot();result=halt(out/'reclaim');rc=p.wait(timeout=45);thread.join(timeout=5);f.close();e.close()
 record={'experiment':'E5a','stage':stage,'block':block,'mode':'active','identity':c,'command':cmd,'activity_returncode':rc,'interrupted_client_expected':True,'activity_events':events,'before_stop':before,'reclaim':result,'followup_block':block+1,'protocol_sha256':protocol_hash};(out/'result.json').write_text(json.dumps(record,indent=2));return record
