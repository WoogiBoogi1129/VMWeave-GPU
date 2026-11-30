import json,subprocess,time,urllib.request,pathlib,sys
from record import ROOT,run
c=json.loads((ROOT/'build/connection.json').read_text());remote='/opt/thesis-campaign/service-qualification-v2';out=ROOT/'raw/p0-service-qualification-v2';out.mkdir()
subprocess.run(c['scp']+[str(ROOT/'build/service-config.properties'),'ubuntu@'+c['ip']+':/opt/thesis-campaign/'],check=True)
env='env VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_MIRROR_DEVICE_VA=1 VMWEAVE_KERNEL_BATCH=0 LD_PRELOAD=/opt/vmweave/lib/libvmweave_guest.so LD_LIBRARY_PATH=/opt/vmweave/lib:/opt/thesis-campaign/build/model-extra/cudnn:/opt/flyt-cuda-libs PYTHONPATH=/opt/thesis-campaign/build/service-extra/python VISION_ROOT=/opt/thesis-campaign/build/service-extra/python/torchvision JAVA_HOME=/opt/thesis-campaign/build/service-extra/java-portable TORCH_CUDNN_V8_API_DISABLED=1 DISABLE_ADDMM_CUDA_LT=1 '
command='mkdir -p '+remote+' && cd '+remote+' && sudo sh -c '+__import__('shlex').quote('nohup setsid '+env+'/opt/torch-venv/bin/python -m ts.model_server --start --foreground --ts-config /opt/thesis-campaign/service-config.properties --model-store /opt/thesis-campaign/build/model-store --models vgg11=vgg11.mar > server.log 2>&1 < /dev/null & echo $! > server.pid')
p,rc=run('p0-torchserve-start',c['ssh']+[command],timeout=30)
base='http://'+c['ip']+':18180';status=[]
for _ in range(180):
 try:
  data=urllib.request.urlopen(base+'/ping',timeout=3).read().decode();status.append({'monotonic_ns':time.monotonic_ns(),'response':data})
  if 'Healthy' in data:break
 except Exception as e:status.append({'monotonic_ns':time.monotonic_ns(),'error':str(e)})
 time.sleep(2)
(out/'readiness.json').write_text(json.dumps(status,indent=2))
body=(ROOT/'raw/gpu3-native-model-vgg11/input.npy').read_bytes()
for i in range(3):
 t=time.monotonic_ns();row={'id':i,'start_ns':t}
 try:
  request=urllib.request.Request(base+'/predictions/vgg11',data=body,headers={'Content-Type':'application/octet-stream'});response=urllib.request.urlopen(request,timeout=300);row.update(status=response.status,body=json.loads(response.read()),duration_ns=time.monotonic_ns()-t)
 except Exception as e:row.update(error=str(e),duration_ns=time.monotonic_ns()-t)
 (out/('request-'+str(i)+'.json')).write_text(json.dumps(row,indent=2));print(json.dumps({k:v for k,v in row.items() if k!='body'}),flush=True)
subprocess.run(c['ssh']+['sudo chmod -R a+rX '+remote],check=True);subprocess.run(c['scp']+['-r','ubuntu@'+c['ip']+':'+remote+'/logs',str(out)],check=False);subprocess.run(c['scp']+['ubuntu@'+c['ip']+':'+remote+'/server.log',str(out)],check=True)
# Only the process group created above is stopped.
run('p0-torchserve-stop',c['ssh']+['sudo sh -c '+__import__('shlex').quote('kill -TERM -- -$(cat '+remote+'/server.pid)')],timeout=30)
