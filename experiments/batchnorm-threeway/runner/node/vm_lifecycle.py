"""Scoped lifecycle, fresh VMI/backend generations; persistent own guest disk."""
import json,time,subprocess,pathlib
from prepare_vm import k,NS,PRIVATE,BASE
from record import ROOT
NAME='comm-1201-p-a'
def snapshot(name=NAME):
 items=k('get','vm,vmi,pods,sharedmemorychannels,channelattachments','-n',NS,'-o','json')['items']
 return {'monotonic_ns':time.monotonic_ns(),'objects':[x for x in items if x['metadata']['name'].startswith(name) or x['metadata']['name'].startswith('virt-launcher-'+name+'-')]}
def phase(x,kind):
 return [y for y in x['objects'] if y['kind']==kind]
def halt(out,name=NAME,timeout=180):
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=False);before=snapshot(name);before['gpu_processes']=subprocess.run(['nvidia-smi','-i','3','--query-compute-apps=pid,process_name,used_gpu_memory','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=10).stdout;(out/'before.json').write_text(json.dumps(before,indent=2));request=time.monotonic_ns();k('patch','vm',name,'-n',NS,'--type=merge','-p','{"spec":{"runStrategy":"Halted"}}');ack=time.monotonic_ns()
 with (out/'timeline.jsonl').open('w') as f:
  while time.monotonic_ns()-request<timeout*1e9:
   x=snapshot(name);x.update(request_ns=request,request_ack_ns=ack);x['gpu_processes']=subprocess.run(['nvidia-smi','-i','3','--query-compute-apps=pid,process_name,used_gpu_memory','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=10).stdout;x['gpu_memory']=subprocess.run(['nvidia-smi','-i','3','--query-gpu=uuid,memory.used','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=10).stdout;shm=BASE/('shm' if name==NAME else name+'-shm');x['shared_files']=[str(p.relative_to(shm)) for p in shm.rglob('*')];x['observation_end_ns']=time.monotonic_ns();f.write(json.dumps(x)+'\n');f.flush()
   channels=phase(x,'SharedMemoryChannel');vmis=phase(x,'VirtualMachineInstance');pods=phase(x,'Pod');attachments=phase(x,'ChannelAttachment')
   if channels and all(y.get('status',{}).get('phase')=='Stopped' for y in channels) and not vmis and not pods and not attachments and not x['shared_files']:
    result={'complete':True,'request_ns':request,'ack_ns':ack,'observed_complete_ns':x['monotonic_ns'],'poll_sleep_s':1,'observation_uncertainty':'Use successive monotonic_ns and observation_end_ns from timeline; collection cost adds to sleep.','elapsed_s':(x['monotonic_ns']-request)/1e9};(out/'result.json').write_text(json.dumps(result,indent=2));return result
   time.sleep(1)
 raise TimeoutError('Own VM full Kubernetes reclaim timeout; inspect timeline, do not remove finalizers')
def start(out,name=NAME,bootstrap=False):
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=False);t=time.monotonic_ns();k('patch','vm',name,'-n',NS,'--type=merge','-p','{"spec":{"runStrategy":"Always"}}')
 opts=['-o','HostKeyAlias='+name,'-i',str(PRIVATE/'guest-key'),'-o','BatchMode=yes','-o','ConnectTimeout=3','-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile='+str(PRIVATE/'known-hosts')]
 for _ in range(120):
  v=k('get','vmi',name,'-n',NS,'--ignore-not-found','-o','json')
  if isinstance(v,dict) and v.get('status',{}).get('phase')=='Running' and v['status'].get('interfaces'):
   ip=v['status']['interfaces'][0].get('ipAddress');ssh=['ssh',*opts,'ubuntu@'+ip]
   if subprocess.run(ssh+['true' if bootstrap else 'sudo test -S /run/vmweave/gpu.sock'],capture_output=True,timeout=5).returncode==0:break
  time.sleep(2)
 else:raise TimeoutError('Own VM start/broker readiness timeout')
 x=snapshot(name);channel=phase(x,'SharedMemoryChannel')[0];workers=[p for p in phase(x,'Pod') if p['metadata']['name'].endswith('-worker')];assert len(workers)==1
 c={'ip':ip,'vm':name,'namespace':NS,'vmi_uid':v['metadata']['uid'],'vm_uid':phase(x,'VirtualMachine')[0]['metadata']['uid'],'channel_uid':channel['metadata']['uid'],'channel_status':channel.get('status',{}),'worker_uid':workers[0]['metadata']['uid'],'worker':workers[0]['metadata']['name'],'ssh':ssh,'scp':['scp',*opts],'ready_ns':time.monotonic_ns(),'start_ns':t}
 (out/'identity.json').write_text(json.dumps(c,indent=2));(out/'resources.json').write_text(json.dumps(x,indent=2));(ROOT/'build/connection.json').write_text(json.dumps(c,indent=2))
 # Actual injection is observed inside this generation, not inferred from Pod spec.

 q=subprocess.run(['kubectl','exec','-n',NS,c['worker'],'--','sh','-c','env | sort; cat /etc/ld.so.preload; sha256sum /usr/local/vgpu/libvgpu.so /opt/vmweave/bin/vmweave-shm-session-worker /opt/vmweave/bin/vmweave-shm-worker 2>/dev/null'],capture_output=True,text=True,timeout=30);(out/'worker-runtime.txt').write_text(q.stdout+q.stderr)
 if not bootstrap:
  assert workers[0]["spec"]["containers"][0]["image"].endswith("8b177b83d5ca27d5224f7656c4bd98db40ad4829def5cba9b92eb4b83cc9c969")
 return c
