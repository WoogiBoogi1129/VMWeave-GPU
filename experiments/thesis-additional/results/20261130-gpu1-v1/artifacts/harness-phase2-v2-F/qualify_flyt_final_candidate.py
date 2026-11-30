"""Fresh candidate generation; preserve original native cuDNN/cuBLAS loader coverage."""
import json,subprocess,pathlib
from record import ROOT,run
import flyt_lifecycle
c=flyt_lifecycle.start(ROOT/'raw/f-final-candidate-candidate-generation');results={'adopted':False,'identity':c}
try:
 run('f-final-candidate-server-select',['kubectl','exec','-n',c['namespace'],'thesis-1130-f-backend','-c','server','--','sh','-c','cp /opt/flyt-test/cricket-rpc-server-module-candidate /opt/flyt-test/cricket-rpc-server; sha256sum /opt/flyt-test/cricket-rpc-server'],timeout=30)
 subprocess.run(c['scp']+[str(ROOT/'build/flyt-module-file-candidate/cpu/cricket-client.so'),'ubuntu@'+c['ip']+':/tmp/flyt-test/cricket-client.so'],check=True)
 subprocess.run(c['ssh']+['cd /tmp/flyt-test && rm -f libcudnn.so.9 libcublas.so.12 libcublasLt.so.12 && ln -sf cricket-client.so libcuda.so.1 && ln -sf cricket-client.so libcuda.so'],check=True)
 subprocess.run(c['scp']+[str(ROOT/'scripts/flyt_cudnn_smoke.py')]+[str(ROOT/'build/guest'/x) for x in ['flyt-probe-file','sequence-v2.cubin','cuobjdump']]+['ubuntu@'+c['ip']+':/tmp/flyt-test/'],check=True)
 subprocess.run(c['ssh']+['sudo mkdir -p /usr/local/cuda/bin && sudo cp /tmp/flyt-test/cuobjdump /usr/local/cuda/bin/cuobjdump; mkdir -p /tmp/flyt-test/combined-file-qual'],check=True)
 subprocess.run(['kubectl','exec','-n',c['namespace'],'thesis-1130-f-backend','-c','server','--','mkdir','-p','/tmp/flyt-test'],check=True)
 with (ROOT/'build/guest/sequence-v2.cubin').open('rb') as f:subprocess.run(['kubectl','exec','-i','-n',c['namespace'],'thesis-1130-f-backend','-c','server','--','sh','-c','cat > /tmp/flyt-test/sequence-v2.cubin'],stdin=f,check=True)
 for name,command in [('cudnn','python3 /tmp/flyt-test/flyt_cudnn_smoke.py'),('module-file','/tmp/flyt-test/flyt-probe-file /tmp/flyt-test/sequence-v2.cubin /tmp/flyt-test/combined-file-qual 0,2,8 1 0 1')]:
  p,rc=run('f-final-candidate-'+name,c['ssh']+['sudo timeout -k 5 90 env -u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test '+command],timeout=110);results[name]={'run_id':p.name,'returncode':rc}
 results['models']={}
 for model in ['vgg11']:
  command='sudo timeout -k 5 180 env -u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test:/opt/thesis-campaign/build/model-extra/cudnn:/opt/flyt-cuda-libs PYTHONPATH=/opt/thesis-campaign/build/model-extra/python CAMPAIGN_ROOT=/opt/thesis-campaign VISION_ROOT=/opt/thesis-campaign/build/model-extra/python/torchvision RESULT_PREFIX=f-final-candidate-model- GROUP=F-SHM TORCH_CUDNN_V8_API_DISABLED=1 DISABLE_ADDMM_CUDA_LT=1 MODEL_ONLY='+model+' /opt/torch-venv/bin/python /opt/thesis-campaign/scripts/model_qualification.py'
  p,rc=run('f-final-candidate-model-'+model,c['ssh']+[command],timeout=210);subprocess.run(c['ssh']+['sudo chmod -R a+rX /opt/thesis-campaign/raw'],check=False);subprocess.run(c['scp']+['-r','ubuntu@'+c['ip']+':/opt/thesis-campaign/raw/f-final-candidate-model-'+model,str(ROOT/'raw')],check=False);results['models'][model]={'run_id':p.name,'returncode':rc}
finally:
 run('f-final-candidate-backend-log',['kubectl','exec','-n',c['namespace'],'thesis-1130-f-backend','-c','server','--','cat','/tmp/node.log'],timeout=30)
 flyt_lifecycle.stop(ROOT/'raw/f-final-candidate-candidate-stop')
 (ROOT/'analysis/f-final-candidate-candidate-results.json').write_text(json.dumps(results,indent=2))
