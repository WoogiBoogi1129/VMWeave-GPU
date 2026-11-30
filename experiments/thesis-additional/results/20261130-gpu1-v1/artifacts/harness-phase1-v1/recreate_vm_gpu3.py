import json,time
from prepare_vm import k,create,ref,NAME,NS,REPO
from record import ROOT
for _ in range(90):
 c=k('get','sharedmemorychannel',NAME,'-n',NS,'-o','json')
 if c.get('status',{}).get('phase')=='Stopped':break
 time.sleep(1)
else:raise RuntimeError('Stopped timeout')
(ROOT/'raw/stale-binding-stopped.json').write_text(json.dumps(c,indent=2))
for kind in ['sharedmemorychannel','gpurequest','vm']:k('delete',kind,NAME,'-n',NS,'--wait=true','--timeout=60s')
vm_spec=json.loads((ROOT/'build'/(NAME+'-VirtualMachine.json')).read_text())['spec']
vm=create('VirtualMachine',NAME,vm_spec,'kubevirt.io/v1')
p=k('get','gpuprofile',NAME+'-gpu3','-n',NS,'-o','json');pvc=k('get','pvc',NAME+'-shm','-n',NS,'-o','json')
req=create('GPURequest',NAME,{'vmRef':ref(vm),'profileRef':ref(p),'count':1,'compute':100,'memory':'8192Mi'},'vmweave.io/v1alpha1');images=json.loads((REPO/'deploy/releases/v0.5.13.json').read_text())['images']
create('SharedMemoryChannel',NAME,{'vmRef':ref(vm),'requestRef':ref(req),'pvcRef':ref(pvc),'lifecycle':'VM','sessions':1,'uid':107,'gid':107,'image':images['helper'],'workerImage':images['worker'],'hookImage':images['hook']},'vmweave.io/v1alpha1')
for _ in range(30):
 c=k('get','sharedmemorychannel',NAME,'-n',NS,'-o','json')
 if c.get('status',{}).get('phase')=='Stopped':break
 time.sleep(1)
else:raise RuntimeError('initial Stopped timeout')
k('patch','vm',NAME,'-n',NS,'--type=merge','-p',json.dumps({'spec':{'runStrategy':'Always'}}));print('Fresh VM UID and channel created')
