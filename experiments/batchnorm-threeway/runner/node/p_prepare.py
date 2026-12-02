from prepare_vm import k,create,ref,BASE,NS,PRIVATE
from stage_bn import stage,remote,home
from record import ROOT
from pathlib import Path
import json,time,subprocess as sp
name='bn-threeway-p'
gpu='GPU-1b4de6a0-88ae-4004-98b9-035906a2473f'
images=json.loads((home/'.worktrees/bn-threeway/deploy/releases/v0.5.14.json').read_text())['images']
prior=ROOT.parent/'20261201-call-transfer-gpu3-v1/build'
for suffix in ['root','shm']:
 vol=name+'-'+suffix;path=BASE/vol;path.mkdir();path.chmod(0o777)
 if suffix=='root':
  sp.run(['cp','--sparse=always',str(BASE/'comm-1201-q-a-root/disk.img'),str(path/'disk.img')],check=True);(path/'disk.img').chmod(0o666)
 pv=json.loads((prior/('comm-1201-q-a-'+suffix+'-PersistentVolume.json')).read_text())['spec']
 pv['local']['path']=str(path);pv['claimRef']['name']=vol;create('PersistentVolume',vol,pv,cluster=True)
 pvc=json.loads((prior/('comm-1201-q-a-'+suffix+'-PersistentVolumeClaim.json')).read_text())['spec'];pvc['volumeName']=vol;create('PersistentVolumeClaim',vol,pvc)
spec=json.loads((prior/'comm-1201-q-a-VirtualMachine.json').read_text())['spec']
spec['template']['spec']['volumes'][0]['persistentVolumeClaim']['claimName']=name+'-root';spec['template']['spec']['domain']['devices']['interfaces'][0]['macAddress']='02:12:02:0b:00:07';spec['runStrategy']='Always'
vm=create('VirtualMachine',name,spec,'kubevirt.io/v1')
opts=['-o','HostKeyAlias='+name,'-i',str(PRIVATE/'guest-key'),'-o','StrictHostKeyChecking=accept-new','-o','BatchMode=yes','-o','ConnectTimeout=3','-o','UserKnownHostsFile='+str(PRIVATE/'known-hosts')]
for _ in range(130):
 v=k('get','vmi',name,'-n',NS,'-o','json','--ignore-not-found')
 if isinstance(v,dict) and v.get('status',{}).get('interfaces'):
  ip=v['status']['interfaces'][0].get('ipAddress')
  if ip:
   c=dict(ip=ip,ssh=['ssh',*opts,'ubuntu@'+ip],scp=['scp',*opts])
   if not sp.run(c['ssh']+['true'],capture_output=True).returncode:break
 time.sleep(2)
else:raise TimeoutError('P bootstrap')
stage(c)
refimg=images['guest-artifacts'];sp.run(['podman','pull',refimg],check=True)
cid=sp.check_output(['podman','create',refimg],text=True).strip()
stagep=ROOT/'build/guest0514';stagep.mkdir()
try:sp.run(['podman','cp',cid+':/opt/vmweave/guest/.',str(stagep)],check=True)
finally:sp.run(['podman','rm',cid],check=True)
sp.run(c['scp']+['-r',str(stagep),'ubuntu@'+ip+':'+remote+'/guest0514'],check=True)
sp.run(c['ssh']+['cd '+remote+'/guest0514 && sudo systemctl stop vmweave-guest-broker && sudo sh ./install_guest_broker.sh "$PWD" && printf "VMWEAVE_BULK_COPY=0\\nVMWEAVE_KERNEL_BATCH=0\\n" | sudo tee /etc/vmweave/guest-broker.env'],check=True)
k('patch','vm',name,'-n',NS,'--type=merge','-p','{"spec":{"runStrategy":"Halted"}}')
for _ in range(120):
 if not k('get','vmi',name,'-n',NS,'--ignore-not-found','-o','name').strip():break
 time.sleep(2)
else:raise TimeoutError('P halt bootstrap')
p=create('GPUProfile',name+'-8192',dict(approved=True,backend='hami',nodeName='gpu-4',gpuUUID=gpu,cores=50,memoryMiB=8192,maxClients=1,hamiNamespace='kube-system',schedulerName='hami-scheduler',runtimeClass='nvidia',workerImage=images['worker']),'vmweave.io/v1alpha1')
q=create('GPURequest',name,dict(vmRef=ref(vm),profileRef=ref(p),count=1,compute=50,memory='8192Mi'),'vmweave.io/v1alpha1')
vol=k('get','pvc',name+'-shm','-n',NS,'-o','json');create('SharedMemoryChannel',name,dict(vmRef=ref(vm),requestRef=ref(q),pvcRef=ref(vol),lifecycle='VM',sessions=1,uid=107,gid=107,image=images['helper'],workerImage=images['worker'],hookImage=images['hook']),'vmweave.io/v1alpha1')
print('P0 prepared halted',flush=True)
