import json,subprocess,time
from record import ROOT,run
import flyt_lifecycle
s=flyt_lifecycle.start(ROOT/'raw/f-compat-qualification-generation')
subprocess.run(s['scp']+[str(ROOT/'build/guest'/x) for x in ['flyt-probe','sequence-v2.ptx']]+['ubuntu@'+s['ip']+':/tmp/flyt-test/'],check=True)
subprocess.run(s['ssh']+['ln -sf cricket-client.so /tmp/flyt-test/libcuda.so.1; ln -sf cricket-client.so /tmp/flyt-test/libcuda.so'],check=True)
p,rc=run('f-compat-ptx-copy-qualification',s['ssh']+['mkdir -p /tmp/flyt-test/ptx-qual; sudo timeout -k 5 60 env -u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test /tmp/flyt-test/flyt-probe /tmp/flyt-test/sequence-v2.ptx /tmp/flyt-test/ptx-qual 0,2,8 1 0 1'],timeout=80)
subprocess.run(s['scp']+[str(ROOT/'scripts/model_qualification.py'),'ubuntu@'+s['ip']+':/opt/thesis-campaign/scripts/'],check=True)
for model in ['vgg11','resnet18','densenet121','efficientnet_b0']:
 cmd='sudo timeout -k 5 180 env -u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test:/opt/thesis-campaign/build/model-extra/cudnn:/opt/flyt-cuda-libs PYTHONPATH=/opt/thesis-campaign/build/model-extra/python CAMPAIGN_ROOT=/opt/thesis-campaign VISION_ROOT=/opt/thesis-campaign/build/model-extra/python/torchvision RESULT_PREFIX=f-compat-model- GROUP=F-SHM TORCH_CUDNN_V8_API_DISABLED=1 DISABLE_ADDMM_CUDA_LT=1 MODEL_ONLY='+model+' /opt/torch-venv/bin/python /opt/thesis-campaign/scripts/model_qualification.py'
 p,rc=run('f-compat-model-'+model,s['ssh']+[cmd],timeout=210)
 subprocess.run(s['ssh']+['sudo chmod -R a+rX /opt/thesis-campaign/raw'],check=False);subprocess.run(s['scp']+['-r','ubuntu@'+s['ip']+':/opt/thesis-campaign/raw/f-compat-model-'+model,str(ROOT/'raw')],check=False)
 if rc:break
run('f-compat-worker-diagnostic',['kubectl','exec','-n',s['namespace'],'thesis-1130-f-backend','-c','server','--','sh','-c','cat /tmp/node.log; ps -ef'],timeout=30)
# Leave this owned generation running for Rodinia and service qualification.
print('F compatibility model qualification done; owned generation retained',flush=True)
