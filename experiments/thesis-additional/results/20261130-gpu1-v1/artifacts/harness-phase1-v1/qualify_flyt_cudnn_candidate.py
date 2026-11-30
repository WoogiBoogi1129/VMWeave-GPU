import pathlib,subprocess,json,shutil,hashlib
from record import ROOT,run
import flyt_lifecycle
candidate=ROOT/'build/flyt-cudnn-handle-candidate/cpu/cricket-rpc-server'
runtime=pathlib.Path('/tmp/vmweave-thesis-20261130/flyt-runtime');shutil.copy2(candidate,runtime/'cricket-rpc-server-candidate')
results={'original':json.loads((ROOT/'analysis/f-cudnn-original-minimal.json').read_text())}
for variant in ['candidate']:
 c=flyt_lifecycle.start(ROOT/'raw'/('f-cudnn-'+variant+'-generation'))
 try:
  if variant=='candidate':
   run('f-cudnn-candidate-server-select',['kubectl','exec','-n',c['namespace'],'thesis-1130-f-backend','-c','server','--','sh','-c','cp /opt/flyt-test/cricket-rpc-server-candidate /opt/flyt-test/cricket-rpc-server; sha256sum /opt/flyt-test/cricket-rpc-server'],timeout=30)
  subprocess.run(c['scp']+[str(ROOT/'scripts/flyt_cudnn_smoke.py'),'ubuntu@'+c['ip']+':/tmp/flyt-test/'],check=True)
  p,rc=run('f-cudnn-'+variant+'-minimal',c['ssh']+['sudo timeout -k 5 60 env -u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test python3 /tmp/flyt-test/flyt_cudnn_smoke.py'],timeout=80);results[variant]={'run_id':p.name,'returncode':rc,'identity':c}
  if variant=='candidate' and rc==0:
   p,rc=run('f-cudnn-candidate-model-staging',['python3',str(ROOT/'scripts/stage_f_models.py')],timeout=600);assert rc==0
   subprocess.run(c['ssh']+['cd /tmp/flyt-test && ln -sf cricket-client.so libcuda.so.1 && ln -sf cricket-client.so libcublas.so.12 && ln -sf cricket-client.so libcublasLt.so.12 && ln -sf cricket-client.so libcudnn.so.9'],check=True)
   results['models']={}
   for model in ['vgg11','resnet18','densenet121','efficientnet_b0']:
    command='sudo timeout -k 5 180 env -u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test:/opt/thesis-campaign/build/model-extra/cudnn:/opt/flyt-cuda-libs PYTHONPATH=/opt/thesis-campaign/build/model-extra/python CAMPAIGN_ROOT=/opt/thesis-campaign VISION_ROOT=/opt/thesis-campaign/build/model-extra/python/torchvision RESULT_PREFIX=f-cudnn-candidate-model- GROUP=F-SHM TORCH_CUDNN_V8_API_DISABLED=1 DISABLE_ADDMM_CUDA_LT=1 MODEL_ONLY='+model+' /opt/torch-venv/bin/python /opt/thesis-campaign/scripts/model_qualification.py'
    p,rc=run('f-cudnn-candidate-model-'+model,c['ssh']+[command],timeout=210);subprocess.run(c['ssh']+['sudo chmod -R a+rX /opt/thesis-campaign/raw'],check=False);subprocess.run(c['scp']+['-r','ubuntu@'+c['ip']+':/opt/thesis-campaign/raw/f-cudnn-candidate-model-'+model,str(ROOT/'raw')],check=False);results['models'][model]={'run_id':p.name,'returncode':rc}
   results['candidate_requires_fresh_E1_and_service_qualification']=True
 finally:
  run('f-cudnn-'+variant+'-backend-log',['kubectl','exec','-n',c['namespace'],'thesis-1130-f-backend','-c','server','--','cat','/tmp/node.log'],timeout=30)
  flyt_lifecycle.stop(ROOT/'raw'/('f-cudnn-'+variant+'-stop'))
results['candidate_sha256']=hashlib.sha256(candidate.read_bytes()).hexdigest();results['adopted']=False;(ROOT/'analysis/f-cudnn-candidate-results.json').write_text(json.dumps(results,indent=2))
