import subprocess,json,pathlib
from record import ROOT
c=json.loads((ROOT/'build/flyt-state.json').read_text());base=pathlib.Path('/home/ubuntu/taeuk/flyt-k8s-poc-github/.local/thesis-isolation-20261012/bundle-stage/opt')
a=subprocess.Popen(['tar','-C',str(base),'-cf','-','torch-venv','flyt-cuda-libs'],stdout=subprocess.PIPE)
b=subprocess.run(c['ssh']+['sudo tar -C /opt -xf -'],stdin=a.stdout);a.stdout.close();assert a.wait()==0 and b.returncode==0
print('Copied existing custom Torch and CUDA user libraries to owned VM',flush=True)
subprocess.run(c['ssh']+['sudo env LD_LIBRARY_PATH=/opt/flyt-cuda-libs /opt/torch-venv/bin/python -c "import torch; print(torch.__version__)"'],check=True)

from record import ROOT
import json,subprocess
c=json.loads((ROOT/'build/flyt-state.json').read_text())
subprocess.run(c['ssh']+['sudo mkdir -p /opt/thesis-campaign/build /opt/thesis-campaign/raw /opt/thesis-campaign/scripts; sudo chown -R ubuntu:ubuntu /opt/thesis-campaign'],check=True)
a=subprocess.Popen(['tar','-C',str(ROOT/'build'),'-cf','-','model-extra','model-cache'],stdout=subprocess.PIPE);b=subprocess.run(c['ssh']+['tar -C /opt/thesis-campaign/build -xf -'],stdin=a.stdout);a.stdout.close();assert a.wait()==0 and b.returncode==0
subprocess.run(c['scp']+[str(ROOT/'scripts/model_qualification.py'),'ubuntu@'+c['ip']+':/opt/thesis-campaign/scripts/'],check=True)
print('Transferred matching torchvision source, cuDNN components, frozen pretrained weights')

