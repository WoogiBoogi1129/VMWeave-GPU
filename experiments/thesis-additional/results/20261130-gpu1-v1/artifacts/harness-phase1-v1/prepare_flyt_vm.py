import pathlib,json,uuid,subprocess
from prepare_vm import k,create,NS,REPO,PRIVATE,LABEL
from record import ROOT
base=pathlib.Path('/tmp/vmweave-thesis-20261130');name='thesis-1130-f-vm';aid=uuid.uuid4().hex;gen=uuid.uuid4().hex
shm=base/'flyt-runtime/shm';alloc=shm/aid;alloc.mkdir(parents=True);shm.chmod(0o777);alloc.chmod(0o777)
with (alloc/'channel').open('wb') as f:f.truncate(2**32)
(alloc/'channel').chmod(0o666);(alloc/'ready.json').write_text(json.dumps({'allocationId':aid,'generation':gen,'regionBytes':2**32}))
root=base/'flyt-root';root.mkdir();root.chmod(0o777);subprocess.run(['qemu-img','convert','-f','qcow2','-O','raw',str(base/'root/disk.qcow2'),str(root/'disk.img')],check=True);(root/'disk.img').chmod(0o666)
for suffix,path,size in [('root',root,'16Gi'),('shm',shm,'4Gi')]:
 pn=name+'-'+suffix
 create('PersistentVolume',pn,{'capacity':{'storage':size},'volumeMode':'Filesystem','accessModes':['ReadWriteOnce'],'persistentVolumeReclaimPolicy':'Retain','storageClassName':'','claimRef':{'namespace':NS,'name':pn},'local':{'path':str(path)},'nodeAffinity':{'required':{'nodeSelectorTerms':[{'matchExpressions':[{'key':'kubernetes.io/hostname','operator':'In','values':['gpu-4']}]}]}}},cluster=True)
 create('PersistentVolumeClaim',pn,{'accessModes':['ReadWriteOnce'],'volumeMode':'Filesystem','storageClassName':'','volumeName':pn,'resources':{'requests':{'storage':size}}})
images=json.loads((REPO/'deploy/releases/v0.5.13.json').read_text())['images']
spec=json.loads((ROOT/'build/thesis-1130-p-a-VirtualMachine.json').read_text())['spec'];spec['template']['spec']['volumes'][0]['persistentVolumeClaim']['claimName']=name+'-root'
hook=[{'args':['--version','v1alpha2'],'image':images['hook'],'pvc':{'name':name+'-shm','sharedComputePath':'/var/run/flyt-channel','volumePath':'/flyt-channel'}}]
spec['template']['metadata']['annotations']={'hooks.kubevirt.io/hookSidecars':json.dumps(hook),'vmweave.io/shm-allocation':aid,'vmweave.io/shm-generation':gen}
spec['runStrategy']='Always';vm=create('VirtualMachine',name,spec,'kubevirt.io/v1');(ROOT/'build/flyt-state.json').write_text(json.dumps({'namespace':NS,'vm':name,'aid':aid,'generation':gen,'root':str(root),'shm':str(shm),'vm_uid':vm['metadata']['uid']},indent=2))
print('FLYT VM created with dedicated 4GiB SHM backing')
