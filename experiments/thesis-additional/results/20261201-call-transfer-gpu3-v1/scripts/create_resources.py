from pathlib import Path
import json,uuid,subprocess,copy,hashlib
from prepare_vm import k,create,ref,REPO,NS,BASE,PRIVATE,LABEL
from record import ROOT
OLD=Path('/home/ubuntu/taeuk/thesis-experiments/20261130-gpu1-v1')
GPU='GPU-1b4de6a0-88ae-4004-98b9-035906a2473f'
images=json.loads((REPO/'deploy/releases/v0.5.13.json').read_text())['images']
pub=(PRIVATE/'guest-key.pub').read_text().strip()
common=json.loads((OLD/'build/thesis-1130-p-a-VirtualMachine.json').read_text())['spec']
common['runStrategy']='Halted';common['template']['metadata']={'labels':LABEL}
common['template']['spec']['volumes'][1]['cloudInitNoCloud']['userData']='#cloud-config\nusers:\n  - name: ubuntu\n    sudo: ALL=(ALL) NOPASSWD:ALL\n    shell: /bin/bash\n    ssh_authorized_keys:\n      - '+pub+'\nssh_pwauth: false\n'
def storage(name,suffix,path,size):
 pv=name+'-'+suffix
 create('PersistentVolume',pv,{'capacity':{'storage':size},'volumeMode':'Filesystem','accessModes':['ReadWriteOnce'],'persistentVolumeReclaimPolicy':'Retain','storageClassName':'','claimRef':{'namespace':NS,'name':pv},'local':{'path':str(path)},'nodeAffinity':{'required':{'nodeSelectorTerms':[{'matchExpressions':[{'key':'kubernetes.io/hostname','operator':'In','values':['gpu-4']}]}]}}},cluster=True)
 create('PersistentVolumeClaim',pv,{'accessModes':['ReadWriteOnce'],'volumeMode':'Filesystem','storageClassName':'','volumeName':pv,'resources':{'requests':{'storage':size}}})
for i,(kind,letter) in enumerate([('P','a'),('P','b'),('F','a'),('F','b')]):
 name='comm-1201-q-'+letter if kind=='P' else ('comm-1201-f-vm' if letter=='a' else 'comm-1201-f-b')
 root=BASE/(name+'-root');root.mkdir();root.chmod(0o777)
 subprocess.run(['qemu-img','convert','-f','qcow2','-O','raw',str(BASE/'template.qcow2'),str(root/'disk.img')],check=True);(root/'disk.img').chmod(0o666)
 spec=copy.deepcopy(common);spec['template']['spec']['volumes'][0]['persistentVolumeClaim']['claimName']=name+'-root'
 spec['template']['spec']['domain']['devices']['interfaces'][0]['macAddress']=f'02:12:01:00:00:{i+1:02x}'
 if kind=='P':
  shm=BASE/(name+'-shm');shm.mkdir();shm.chmod(0o777)
 else:
  runtime=BASE/('flyt-runtime' if letter=='a' else 'flyt-pair-b-runtime');shm=runtime/'shm';aid=uuid.uuid4().hex;gen=uuid.uuid4().hex;alloc=shm/aid;alloc.mkdir(parents=True);shm.chmod(0o777);alloc.chmod(0o777)
  with (alloc/'channel').open('wb') as f:f.truncate(2**32)
  (alloc/'channel').chmod(0o666);(alloc/'ready.json').write_text(json.dumps({'allocationId':aid,'generation':gen,'regionBytes':2**32}))
  hook=[{'args':['--version','v1alpha2'],'image':images['hook'],'pvc':{'name':name+'-shm','sharedComputePath':'/var/run/flyt-channel','volumePath':'/flyt-channel'}}]
  spec['template']['metadata']['annotations']={'hooks.kubevirt.io/hookSidecars':json.dumps(hook),'vmweave.io/shm-allocation':aid,'vmweave.io/shm-generation':gen}
 storage(name,'root',root,'16Gi');storage(name,'shm',shm,'4Gi' if kind=='F' else '1Gi')
 vm=create('VirtualMachine',name,spec,'kubevirt.io/v1')
 if kind=='P':
  profile=create('GPUProfile',name+'-8192',{'approved':True,'backend':'hami','nodeName':'gpu-4','gpuUUID':GPU,'cores':50,'memoryMiB':8192,'maxClients':1,'hamiNamespace':'kube-system','schedulerName':'hami-scheduler','runtimeClass':'nvidia','workerImage':images['worker']},'vmweave.io/v1alpha1')
  req=create('GPURequest',name,{'vmRef':ref(vm),'profileRef':ref(profile),'count':1,'compute':50,'memory':'8192Mi'},'vmweave.io/v1alpha1');pvc=k('get','pvc',name+'-shm','-n',NS,'-o','json')
  create('SharedMemoryChannel',name,{'vmRef':ref(vm),'requestRef':ref(req),'pvcRef':ref(pvc),'lifecycle':'VM','sessions':1,'uid':107,'gid':107,'image':images['helper'],'workerImage':images['worker'],'hookImage':images['hook']},'vmweave.io/v1alpha1')
 else:
  (ROOT/'build'/('flyt-state.json' if letter=='a' else 'flyt-pair-b-state.json')).write_text(json.dumps({'namespace':NS,'vm':name,'aid':aid,'generation':gen,'root':str(root),'shm':str(shm),'vm_uid':vm['metadata']['uid']},indent=2))
 print(name,'created halted',flush=True)
(ROOT/'artifacts/resource-creation.json').write_text(json.dumps({'base_disk_image':'localhost/flyt-evidence-guest:16g-20260922','image_id':'6ea1eaa6d86968455803f4242cf79c21449b1e45f8c85072332f534f2d46de84','backing':'Own /dev/shm directory; large free RAM selected to avoid host disk-pressure; timed regions exclude disk initialization','template_sha256':hashlib.sha256((BASE/'template.qcow2').read_bytes()).hexdigest(),'vm_policies':{'vcpus':8,'memory_GiB':16,'vCPU_pinning':False,'P_HAMi_cores_each':50,'P_HAMi_MiB_each':8192,'F_requested_SM_each':94,'F_MiB_each':8192,'pair_backends_during_solo_transfer':True}},indent=2))
