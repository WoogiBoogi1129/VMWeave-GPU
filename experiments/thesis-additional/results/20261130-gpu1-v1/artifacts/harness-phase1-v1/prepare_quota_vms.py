import json,subprocess,pathlib,copy
from prepare_vm import k,create,ref,REPO,NS,BASE,PRIVATE,LABEL
from record import ROOT
images=json.loads((REPO/'deploy/releases/v0.5.13.json').read_text())['images']
for letter,quota in [('a',1024),('b',4096)]:
 name='thesis-1130-q-'+letter
 for suffix in ['root','shm']:
  d=BASE/(name+'-'+suffix);d.mkdir(exist_ok=False);d.chmod(0o777)
  if suffix=='root':
   subprocess.run(['qemu-img','convert','-f','qcow2','-O','raw',str(BASE/'root/disk.qcow2'),str(d/'disk.img')],check=True);(d/'disk.img').chmod(0o666)
  size='16Gi' if suffix=='root' else '1Gi';pv=name+'-'+suffix
  create('PersistentVolume',pv,{'capacity':{'storage':size},'volumeMode':'Filesystem','accessModes':['ReadWriteOnce'],'persistentVolumeReclaimPolicy':'Retain','storageClassName':'','claimRef':{'namespace':NS,'name':pv},'local':{'path':str(d)},'nodeAffinity':{'required':{'nodeSelectorTerms':[{'matchExpressions':[{'key':'kubernetes.io/hostname','operator':'In','values':['gpu-4']}]}]}}},cluster=True)
  create('PersistentVolumeClaim',pv,{'accessModes':['ReadWriteOnce'],'volumeMode':'Filesystem','storageClassName':'','volumeName':pv,'resources':{'requests':{'storage':size}}})
 profile=create('GPUProfile',name+'-'+str(quota),{'approved':True,'backend':'hami','nodeName':'gpu-4','gpuUUID':'GPU-1b4de6a0-88ae-4004-98b9-035906a2473f','cores':50,'memoryMiB':quota,'maxClients':1,'hamiNamespace':'kube-system','schedulerName':'hami-scheduler','runtimeClass':'nvidia','workerImage':images['worker']},'vmweave.io/v1alpha1')
 spec=json.loads((ROOT/'build/thesis-1130-p-a-VirtualMachine.json').read_text())['spec'];spec['runStrategy']='Halted';spec['template']['spec']['volumes'][0]['persistentVolumeClaim']['claimName']=name+'-root'
 vm=create('VirtualMachine',name,spec,'kubevirt.io/v1');pvc=k('get','pvc',name+'-shm','-n',NS,'-o','json')
 req=create('GPURequest',name,{'vmRef':ref(vm),'profileRef':ref(profile),'count':1,'compute':50,'memory':str(quota)+'Mi'},'vmweave.io/v1alpha1')
 create('SharedMemoryChannel',name,{'vmRef':ref(vm),'requestRef':ref(req),'pvcRef':ref(pvc),'lifecycle':'VM','sessions':1,'uid':107,'gid':107,'image':images['helper'],'workerImage':images['worker'],'hookImage':images['hook']},'vmweave.io/v1alpha1')
 print(name,quota,'Halted',flush=True)
