import pathlib,subprocess,time,json,urllib.request,os
from record import ROOT,run
out=ROOT/'raw/native-service-qualification-v2';out.mkdir();config=(ROOT/'build/service-config.properties').read_text().replace('http://0.0.0.0:18180','http://127.0.0.1:18180');(out/'config.properties').write_text(config)
cmd=['taskset','-c','32-39','podman','run','--rm','--name','thesis-native-service-qual','--network','host','--device','/dev/nvidia3','--device','/dev/nvidiactl','--device','/dev/nvidia-uvm','--device','/dev/nvidia-uvm-tools','-v',str(ROOT)+':/campaign','-v',str(ROOT/'build/driver')+':/driver:ro','-v','/home/ubuntu/taeuk/flyt-k8s-poc-github/.local/thesis-isolation-20261012/bundle-stage/opt/torch-venv:/torch:ro','-w','/campaign/raw/native-service-qualification-v2','-e','PYTHONPATH=/torch/lib/python3.10/site-packages','-e','VISION_ROOT=/usr/local/lib/python3.10/dist-packages/torchvision','-e','LD_LIBRARY_PATH=/driver:/usr/local/cuda/lib64','-e','CUDA_VISIBLE_DEVICES=GPU-1b4de6a0-88ae-4004-98b9-035906a2473f','-e','TORCH_CUDNN_V8_API_DISABLED=1','-e','DISABLE_ADDMM_CUDA_LT=1','--entrypoint','python3','localhost/thesis-service-env:20261130','-m','ts.model_server','--start','--foreground','--ts-config','/campaign/raw/native-service-qualification-v2/config.properties','--model-store','/campaign/build/model-store','--models','vgg11=vgg11.mar']
(out/'command.json').write_text(json.dumps(cmd,indent=2));log=(out/'server.log').open('w');p=subprocess.Popen(cmd,stdout=log,stderr=subprocess.STDOUT);base='http://127.0.0.1:18180'
try:
 for _ in range(120):
  if p.poll() is not None:raise RuntimeError('server exited '+str(p.returncode))
  try:
   data=urllib.request.urlopen(base+'/ping',timeout=2).read().decode()
   if 'Healthy' in data:break
  except Exception:pass
  time.sleep(1)
 for i in range(3):
  t=time.monotonic_ns();req=urllib.request.Request(base+'/predictions/vgg11',data=(ROOT/'raw/gpu3-native-model-vgg11/input.npy').read_bytes(),headers={'Content-Type':'application/octet-stream'});response=urllib.request.urlopen(req,timeout=180);row={'id':i,'status':response.status,'body':json.loads(response.read()),'duration_ns':time.monotonic_ns()-t};(out/f'request-{i}.json').write_text(json.dumps(row));print(i,row['duration_ns'],flush=True)
finally:
 run('native-service-stop',['podman','stop','-t','10','thesis-native-service-qual'],timeout=30);p.wait(timeout=30);log.close()
