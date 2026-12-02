import subprocess as sp,json,sys,pathlib
from record import ROOT
old=ROOT.parent/'20261130-gpu1-v1'; home=ROOT.parents[1]
remote='/home/ubuntu/bn-threeway'
def stage(c):
 def sh(cmd):return sp.check_output(c['ssh']+[cmd],text=True)
 def tar(src,names,dest):
  t=sp.Popen(['tar','-C',str(src),'-cf','-',*names],stdout=sp.PIPE)
  r=sp.run(c['ssh']+['tar -C '+dest+' -xf -'],stdin=t.stdout);t.stdout.close();assert t.wait()==r.returncode==0
 print(sh('df -h /; mkdir -p '+remote+'/build/model-cache/hub/checkpoints '+remote+'/raw'))
 tar(home/'flyt-k8s-poc-github/.local/thesis-isolation-20261012/bundle-stage/opt',['torch-venv','flyt-cuda-libs'],remote)
 tar(old/'build',['model-extra','service-extra'],remote+'/build')
 cache=home/'reports/bn-dev/models/build/model-cache/hub/checkpoints';tar(cache,[p.name for p in cache.glob('*.pth') if 'vgg' not in p.name],remote+'/build/model-cache/hub/checkpoints')
 sp.run(c['scp']+[str(old/'scripts/model_qualification.py'),str(home/'.worktrees/bn-inference/tests/integration/batchnorm_inference.py'),'ubuntu@'+c['ip']+':'+remote+'/'],check=True)
if __name__=='__main__':stage(json.loads(pathlib.Path(sys.argv[1]).read_text()))
