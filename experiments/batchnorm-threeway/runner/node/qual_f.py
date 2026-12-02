from record import ROOT
from stage_bn import remote
from reset_f_client import reset
import subprocess as sp,json
import flyt_pair_lifecycle as f
f.stop('a',ROOT/'raw/stop-baseline')
c=f.start('a',ROOT/'raw/candidate-start')
env=f'cd {remote} && sudo timeout -k 5 450 env LD_LIBRARY_PATH=/tmp/flyt-test:{remote}/build/model-extra/cudnn:{remote}/flyt-cuda-libs PYTHONPATH={remote}/build/model-extra/python CAMPAIGN_ROOT={remote} VISION_ROOT={remote}/build/model-extra/python/torchvision TORCH_CUDNN_V8_API_DISABLED=1 DISABLE_ADDMM_CUDA_LT=1 '
for label,args in [('single64','./torch-venv/bin/python ./batchnorm_inference.py --device cuda --channels 64')]+[(m,'MODEL_ONLY='+m+' GROUP=F-SHM RESULT_PREFIX=bn-rpc- ./torch-venv/bin/python ./model_qualification.py') for m in ['resnet18','densenet121','efficientnet_b0']]:
 reset(c,ROOT/'raw'/('reset-qual-'+label))
 r=sp.run(c['ssh']+[env+args],capture_output=True,text=True)
 (ROOT/'raw'/('candidate-'+label+'.txt')).write_text(str(r.returncode)+'\n'+r.stdout+r.stderr)
 print(label,r.returncode,flush=True)
 if label!='single64':
  sp.run(c['scp']+['-r','ubuntu@'+c['ip']+':'+remote+'/raw/bn-rpc-'+label,str(ROOT/'raw')])
 log=sp.check_output(['kubectl','exec','-n',c['namespace'],'comm-1201-f-backend','-c','server','--','cat','/tmp/node.log'],text=True);(ROOT/'raw/f-server-qual.log').write_text(log)
