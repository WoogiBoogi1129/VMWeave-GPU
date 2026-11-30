import json,time,sys
from prepare_vm import k,create,ref,NS,REPO,LABEL
from record import ROOT
name=sys.argv[1];quota=int(sys.argv[2]);cores=50
channel=k('get','sharedmemorychannel',name,'-n',NS,'-o','json');assert channel['status']['phase']=='Stopped'
ledger=[json.loads(line) for line in (ROOT/'build/owned.jsonl').read_text().splitlines()]
for kind in ['SharedMemoryChannel','GPURequest','VirtualMachine']:
 current=k('get',kind,name,'-n',NS,'-o','json')
 assert all(current['metadata'].get('labels',{}).get(key)==value for key,value in LABEL.items()),'Ownership label mismatch'
 assert any(row['kind']==kind and row['name']==name and row['namespace']==NS and row['uid']==current['metadata']['uid'] for row in ledger),'Unrecorded object UID'
 if kind=='VirtualMachine':assert current['spec']['runStrategy']=='Halted' and current['status']['printableStatus']=='Stopped'
assert not isinstance(k('get','vmi',name,'-n',NS,'--ignore-not-found','-o','json'),dict),'Existing VMI must be fully stopped'
for kind in ['sharedmemorychannel','gpurequest','vm']:k('delete',kind,name,'-n',NS,'--wait=true','--timeout=60s')
images=json.loads((REPO/'deploy/releases/v0.5.13.json').read_text())['images'];pn=name+'-'+str(quota);profile=k('get','gpuprofile',pn,'-n',NS,'--ignore-not-found','-o','json')
if not isinstance(profile,dict):profile=create('GPUProfile',pn,{'approved':True,'backend':'hami','nodeName':'gpu-4','gpuUUID':'GPU-1b4de6a0-88ae-4004-98b9-035906a2473f','cores':cores,'memoryMiB':quota,'maxClients':1,'hamiNamespace':'kube-system','schedulerName':'hami-scheduler','runtimeClass':'nvidia','workerImage':images['worker']},'vmweave.io/v1alpha1')
spec=json.loads((ROOT/'build'/(name+'-VirtualMachine.json')).read_text())['spec'];spec['runStrategy']='Halted';spec['template']['spec']['domain']['devices']['interfaces'][0]['macAddress']=json.loads((ROOT/'build/stable-macs.json').read_text())[name];vm=create('VirtualMachine',name,spec,'kubevirt.io/v1');pvc=k('get','pvc',name+'-shm','-n',NS,'-o','json');req=create('GPURequest',name,{'vmRef':ref(vm),'profileRef':ref(profile),'count':1,'compute':cores,'memory':str(quota)+'Mi'},'vmweave.io/v1alpha1');create('SharedMemoryChannel',name,{'vmRef':ref(vm),'requestRef':ref(req),'pvcRef':ref(pvc),'lifecycle':'VM','sessions':1,'uid':107,'gid':107,'image':images['helper'],'workerImage':images['worker'],'hookImage':images['hook']},'vmweave.io/v1alpha1')
for _ in range(30):
 c=k('get','sharedmemorychannel',name,'-n',NS,'-o','json')
 if c.get('status',{}).get('phase')=='Stopped':break
 time.sleep(1)
else:raise TimeoutError('fresh channel initial Stopped')
print(name,quota,'reconfigured while stopped; new VM/Request/Channel UIDs')
