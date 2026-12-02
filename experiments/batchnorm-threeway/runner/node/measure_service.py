import pathlib,subprocess,time,json,urllib.request,shlex,os
from record import ROOT,run
import service_load
from capture_generation import capture
from stage_bn import remote as guest_root,old

def measure(group,block,stage,model,c=None,loads=((.5,8),(2.,24))):
 service_load.select(model)
 out=ROOT/'raw'/f'{stage}-E2-b{block:02d}-{group}-{model}';out.mkdir();native=group=='N';remote=guest_root+'/'+out.name;local_log=None;p=None;container=f'bn-threeway-{stage}-{block}-{model}'
 config=(ROOT/'build/service-config.properties').read_text();config=config.replace('http://0.0.0.0:18180','http://127.0.0.1:18180') if native else config;(out/'config.properties').write_text(config)
 if native:
  command=['taskset','-c','32-39','podman','run','--rm','--name',container,'--network','host','--device','/dev/nvidia3','--device','/dev/nvidiactl','--device','/dev/nvidia-uvm','--device','/dev/nvidia-uvm-tools','-v',str(ROOT)+':/campaign','-v',str(old/'build/driver')+':/driver:ro','-v','/home/ubuntu/taeuk/flyt-k8s-poc-github/.local/thesis-isolation-20261012/bundle-stage/opt/torch-venv:/torch:ro','-w','/campaign/raw/'+out.name,'-e','PYTHONPATH=/torch/lib/python3.10/site-packages','-e','VISION_ROOT=/usr/local/lib/python3.10/dist-packages/torchvision','-e','LD_LIBRARY_PATH=/driver:/usr/local/cuda/lib64','-e','CUDA_VISIBLE_DEVICES=0','-e','TORCH_CUDNN_V8_API_DISABLED=1','-e','DISABLE_ADDMM_CUDA_LT=1','--entrypoint','python3','localhost/thesis-service-env:20261130','-m','ts.model_server','--start','--foreground','--ts-config','/campaign/raw/'+out.name+'/config.properties','--model-store','/campaign/build/model-store','--models',model+'='+model+'.mar']
  local_log=(out/'server.log').open('w');p=subprocess.Popen(command,stdout=local_log,stderr=subprocess.STDOUT);base='http://127.0.0.1:18180'
 else:
  subprocess.run(c['ssh']+['mkdir -p '+remote],check=True);subprocess.run(c['scp']+[str(out/'config.properties'),'ubuntu@'+c['ip']+':'+remote+'/config.properties'],check=True)
  env='env VMWEAVE_STATE_CACHE=0 VMWEAVE_BULK_COPY=0 VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_MIRROR_DEVICE_VA=1 VMWEAVE_KERNEL_BATCH=0 LD_PRELOAD=/opt/vmweave/lib/libvmweave_guest.so LD_LIBRARY_PATH=/opt/vmweave/lib:'+guest_root+'/build/model-extra/cudnn:'+guest_root+'/flyt-cuda-libs PYTHONPATH='+guest_root+'/build/service-extra/python VISION_ROOT='+guest_root+'/build/service-extra/python/torchvision JAVA_HOME='+guest_root+'/build/service-extra/java-portable TORCH_CUDNN_V8_API_DISABLED=1 DISABLE_ADDMM_CUDA_LT=1 '
  if group=='F-SHM':
   env='env -u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test:'+guest_root+'/build/model-extra/cudnn:'+guest_root+'/flyt-cuda-libs PYTHONPATH='+guest_root+'/build/service-extra/python VISION_ROOT='+guest_root+'/build/service-extra/python/torchvision JAVA_HOME='+guest_root+'/build/service-extra/java-portable TORCH_CUDNN_V8_API_DISABLED=1 DISABLE_ADDMM_CUDA_LT=1 '
  command=c['ssh']+['cd '+remote+' && sudo sh -c '+shlex.quote('nohup setsid '+env+''+guest_root+'/torch-venv/bin/python -m ts.model_server --start --foreground --ts-config '+remote+'/config.properties --model-store '+guest_root+'/build/model-store --models '+model+'='+model+'.mar > server.log 2>&1 < /dev/null & echo $! > server.pid')];run(out.name+'-start',command,timeout=30);base='http://'+c['ip']+':18180'
 (out/'context.json').write_text(json.dumps({'command':command,'identity':c,'group':group,'block':block,'stage':stage,'started_ns':time.monotonic_ns(),'model':model,'batch_size':1,'workers':1,'dynamic_batching':False},indent=2))
 try:
  for _ in range(180):
   if p is not None and p.poll() is not None:raise RuntimeError('Native service exited '+str(p.returncode))
   try:
    if 'Healthy' in urllib.request.urlopen(base+'/ping',timeout=2).read().decode():break
   except Exception:pass
   time.sleep(2)
  else:raise TimeoutError('Service startup timeout')
  readiness=[];deadline=time.monotonic()+600
  while time.monotonic()<deadline:
   row={'host_ns':time.monotonic_ns()}
   try:
    if native:models=json.loads(urllib.request.urlopen('http://127.0.0.1:18181/models/'+model,timeout=3).read())
    else:
     probe=f"import urllib.request;print(urllib.request.urlopen('http://127.0.0.1:18181/models/{model}',timeout=3).read().decode())"
     rr=subprocess.run(c['ssh']+['python3 -c '+shlex.quote(probe)],capture_output=True,text=True,timeout=10);row['returncode']=rr.returncode;models=json.loads(rr.stdout)
    row['models']=models;workers=[w for m in models for w in m.get('workers',[])];ready=len(workers)==1 and all(w.get('status')=='READY' for w in workers)
   except Exception as exc:row['error']=str(exc);ready=False
   row['end_ns']=time.monotonic_ns();readiness.append(row)
   (out/'model-readiness.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in readiness))
   if ready:break
   time.sleep(2)
  else:raise TimeoutError('Model worker not READY within600s')
  warm=[];start=time.monotonic_ns()
  while len(warm)<10 or time.monotonic_ns()-start<2e9:
   row=service_load.request(base,len(warm),time.monotonic_ns(),warm=True);warm.append(row)
   (out/'warmup.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in warm))
   if row.get('status')!=200:raise RuntimeError('Service warmup failure '+str(row))
  (out/'warmup.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in warm))
  for rate,count in loads:service_load.run(base,out/('load-'+str(rate)),rate,count,stage)
  if not native:capture(c,out/'live-runtime-mappings',group,pod='comm-1201-f-backend')
  else:
   run(out.name+'-live-runtime',['podman','exec',container,'sh','-c','for f in /proc/[0-9]*/maps; do if test -r "$f"; then sed -n "/libcuda\\|libcublas\\|libcudnn\\|libtorch/p" "$f"; fi; done'],timeout=30)
 finally:
  if native:
   run(out.name+'-stop',['podman','stop','-t','10',container],timeout=30)
   if p is not None:p.wait(timeout=30)
   if local_log:local_log.close()
  else:
   run(out.name+'-stop',c['ssh']+['sudo bash -c '+shlex.quote('/bin/kill -TERM -- -$(cat '+remote+'/server.pid)')],timeout=30)
   subprocess.run(c['ssh']+['sudo chmod -R a+rX '+remote],check=False);subprocess.run(c['scp']+['-r','ubuntu@'+c['ip']+':'+remote+'/logs',str(out)],capture_output=True);subprocess.run(c['scp']+['ubuntu@'+c['ip']+':'+remote+'/server.log',str(out)],capture_output=True)
 validation=subprocess.run([str(old/'build/analysis-venv/bin/python'),str(ROOT/'scripts/validate_service.py'),str(out)],capture_output=True,text=True,timeout=60);(out/'validation-command.json').write_text(json.dumps({'rc':validation.returncode,'stdout':validation.stdout,'stderr':validation.stderr},indent=2));return validation.returncode==0
