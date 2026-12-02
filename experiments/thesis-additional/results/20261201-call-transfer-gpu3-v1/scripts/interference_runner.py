"""Controlled host start barrier and host-observed execution windows for E4."""
import pathlib,subprocess,time,json,threading,queue,urllib.request,hashlib
from record import ROOT
class Client:
 def __init__(self,c,group,kind,out,duration):
  self.c=c;self.out=pathlib.Path(out);self.out.mkdir();self.q=queue.Queue();self.events=[];self.f=(self.out/'stdout.txt').open('w');self.e=(self.out/'stderr.txt').open('w')
  folder='/tmp/thesis-guest' if group=='P0' else '/tmp/flyt-test'
  env='VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_MIRROR_DEVICE_VA=1 VMWEAVE_KERNEL_BATCH=0 VMWEAVE_BULK_COPY=0 LD_PRELOAD=/opt/vmweave/lib/libvmweave_guest.so LD_LIBRARY_PATH=/opt/vmweave/lib:/tmp/thesis-guest' if group=='P0' else '-u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test'
  if group=='F-SHM':
   from reset_f_client import reset
   reset(c,self.out)
  self.command=c['ssh']+['sudo timeout -k 5 240 env '+env+' '+folder+'/interference-probe '+kind+' 2 '+str(duration)]
  self.p=subprocess.Popen(self.command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=self.e,text=True,bufsize=1)
  def reader():
   for line in self.p.stdout:
    now=time.monotonic_ns();self.f.write(line);self.f.flush()
    if line.startswith('{'):
     try:r=json.loads(line);r['host_received_ns']=now;self.events.append(r);self.q.put(r)
     except ValueError:pass
   self.q.put({'event':'EOF','host_received_ns':time.monotonic_ns()})
  self.thread=threading.Thread(target=reader);self.thread.start();self.wait('READY',180)
 def wait(self,event,timeout):
  end=time.monotonic()+timeout
  while time.monotonic()<end:
   x=self.q.get(timeout=max(.1,end-time.monotonic()))
   if x['event']==event:return x
   if x['event']=='EOF':raise RuntimeError('probe EOF before '+event)
  raise TimeoutError(event)
 def go(self):
  self.send_start_ns=time.monotonic_ns();self.p.stdin.write('G\n');self.p.stdin.flush();self.send_end_ns=time.monotonic_ns()
 def finish(self):
  result=self.wait('RESULT',180);self.p.stdin.close();rc=self.p.wait(timeout=30);self.thread.join(timeout=5);self.f.close();self.e.close();record={'command':self.command,'identity':self.c,'events':self.events,'host_start_send_ns':self.send_start_ns,'host_start_sent_ns':self.send_end_ns,'returncode':rc,'result':result,'valid':rc==0 and result.get('correct') is True};(self.out/'result.json').write_text(json.dumps(record,indent=2));return record

def trial(group,block,kind,configuration,ca,cb,stage,duration=10):
 out=ROOT/'raw'/f'{stage}-E4-b{block:02d}-{group}-{kind}-{configuration}';out.mkdir();clients={};timeline=[];stop=threading.Event()
 def observe():
  while not stop.is_set():
   t=time.monotonic_ns();r={'host_ns':t}
   for key,cmd in [('device',['nvidia-smi','-i','3','--query-gpu=uuid,utilization.gpu,memory.used','--format=csv,noheader,nounits']),('processes',['nvidia-smi','-i','3','--query-compute-apps=pid,process_name,used_gpu_memory','--format=csv,noheader,nounits'])]:
    p=subprocess.run(cmd,capture_output=True,text=True,timeout=10);r[key]=p.stdout;r[key+'_rc']=p.returncode
   r['end_ns']=time.monotonic_ns();timeline.append(r);stop.wait(max(0,1-(time.monotonic_ns()-t)/1e9))
 monitor=threading.Thread(target=observe);monitor.start()
 pmonlog=(out/'pmon.txt').open('w');pmonerr=(out/'pmon-stderr.txt').open('w');pmon=subprocess.Popen(['nvidia-smi','pmon','-i','3','-s','um','-d','1'],stdout=subprocess.PIPE,stderr=pmonerr,text=True)
 def read_pmon():
  for line in pmon.stdout:pmonlog.write(str(time.monotonic_ns())+' '+line);pmonlog.flush()
 pt=threading.Thread(target=read_pmon);pt.start()
 try:
  for side,c in [('A',ca),('B',cb)]:
   if configuration in [side,'AB']:clients[side]=Client(c,group,kind,out/side,duration)
  for client in clients.values():client.go()
  results={side:client.finish() for side,client in clients.items()}
 finally:
  for client in clients.values():
   if client.p.poll() is None:
    client.p.terminate()
    try:client.p.wait(timeout=5)
    except subprocess.TimeoutExpired:client.p.kill()
  pmon.terminate();pmon.wait(timeout=5);pt.join(timeout=5);pmonlog.close();pmonerr.close()
  stop.set();monitor.join(timeout=15);(out/'gpu-timeline.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in timeline))
 windows={}
 for side,r in results.items():
  start=next(x['host_received_ns'] for x in r['events'] if x['event']=='START');end=next(x['host_received_ns'] for x in r['events'] if x['event']=='MEASURE_END');windows[side]={'host_received_start_ns':start,'host_received_end_ns':end,'start_command_sent_ns':r['host_start_sent_ns']}
 gpu_windows={side:next(x for x in r['events'] if x['event']=='GPU_WINDOW') for side,r in results.items()}
 gpu_overlap=max(0,min(x['end_ns'] for x in gpu_windows.values())-max(x['start_ns'] for x in gpu_windows.values()))/1e9 if len(gpu_windows)==2 else None
 overlap=max(0,min(x['host_received_end_ns'] for x in windows.values())-max(x['host_received_start_ns'] for x in windows.values()))/1e9 if len(windows)==2 else None
 record={'experiment':'E4','stage':stage,'protocol_sha256':hashlib.sha256((ROOT/'protocol.json').read_bytes()).hexdigest(),'probe_sha256':hashlib.sha256((ROOT/'build/guest/interference-probe').read_bytes()).hexdigest(),'block':block,'group':group,'kind':kind,'configuration':configuration,'valid':all(x['valid'] for x in results.values()),'active_windows':windows,'gpu_windows':gpu_windows,'gpu_clock_overlap_s':gpu_overlap,'gpu_window_scope':'Same-device globaltimer timestamps bracket synchronized work loops; gaps and scheduling pauses included, not proof of simultaneous hardware kernel residency.','host_observed_overlap_s':overlap,'overlap_scope':'Overlapping continuous synchronized GPU work intervals, delimited by host-received START/MEASURE_END; includes uncalibrated network reporting delay, not proof of simultaneous hardware kernel residency. GPU process presence/utilization timeline and per-PID pmon samples provided; hardware overlap remains unproven if per-PID metrics are unavailable.','results':{side:r['result'] for side,r in results.items()}};(out/'result.json').write_text(json.dumps(record,indent=2));print(json.dumps({k:v for k,v in record.items() if k not in ['results','active_windows']}),flush=True);return record
