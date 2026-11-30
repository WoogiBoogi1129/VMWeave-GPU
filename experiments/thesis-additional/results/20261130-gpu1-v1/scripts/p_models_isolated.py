import json,subprocess
from record import ROOT,run
c=json.loads((ROOT/'build/connection.json').read_text());subprocess.run(c['scp']+[str(ROOT/'scripts/model_qualification.py'),'ubuntu@'+c['ip']+':/opt/thesis-campaign/scripts/'],check=True)
for model in ['resnet18','densenet121','efficientnet_b0']:
 cmd='sudo timeout -k 10 300 env VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_MIRROR_DEVICE_VA=1 VMWEAVE_KERNEL_BATCH=0 VMWEAVE_TRACE_REQUESTS=1 LD_PRELOAD=/opt/vmweave/lib/libvmweave_guest.so LD_LIBRARY_PATH=/opt/vmweave/lib:/opt/thesis-campaign/build/model-extra/cudnn:/opt/flyt-cuda-libs PYTHONPATH=/opt/thesis-campaign/build/model-extra/python CAMPAIGN_ROOT=/opt/thesis-campaign VISION_ROOT=/opt/thesis-campaign/build/model-extra/python/torchvision RESULT_PREFIX=p0-isolated-model- GROUP=P0 TORCH_CUDNN_V8_API_DISABLED=1 DISABLE_ADDMM_CUDA_LT=1 MODEL_ONLY='+model+' /opt/torch-venv/bin/python /opt/thesis-campaign/scripts/model_qualification.py'
 p,rc=run('p0-isolated-'+model,c['ssh']+[cmd],timeout=330)
 subprocess.run(c['ssh']+['sudo chmod -R a+rX /opt/thesis-campaign/raw'],check=True)
 subprocess.run(c['scp']+['-r','ubuntu@'+c['ip']+':/opt/thesis-campaign/raw/p0-isolated-model-'+model,str(ROOT/'raw')],check=True)
