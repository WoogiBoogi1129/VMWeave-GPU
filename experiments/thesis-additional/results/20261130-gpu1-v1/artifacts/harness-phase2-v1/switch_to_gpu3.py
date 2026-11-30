import json,time
from prepare_vm import k,create,ref,NAME,NS,REPO
from record import ROOT
for _ in range(60):
 c=k('get','sharedmemorychannel',NAME,'-n',NS,'-o','json')
 if c.get('status',{}).get('phase')=='Stopped':break
 time.sleep(1)
else:raise RuntimeError('previous allocation not stopped')
(ROOT/'raw/gpu1-allocation-stopped.json').write_text(json.dumps(c,indent=2))
k('delete','sharedmemorychannel',NAME,'-n',NS,'--wait=true','--timeout=60s')
k('delete','gpurequest',NAME,'-n',NS,'--wait=true','--timeout=60s')
old=k('get','gpuprofile',NAME,'-n',NS,'-o','json');spec=old['spec'];spec['gpuUUID']='GPU-1b4de6a0-88ae-4004-98b9-035906a2473f'
p=create('GPUProfile',NAME+'-gpu3',spec,'vmweave.io/v1alpha1')
vm=k('get','vm',NAME,'-n',NS,'-o','json');assert vm['spec']['runStrategy']=='Halted'
pvc=k('get','pvc',NAME+'-shm','-n',NS,'-o','json');req=create('GPURequest',NAME,{'vmRef':ref(vm),'profileRef':ref(p),'count':1,'compute':100,'memory':'8192Mi'},'vmweave.io/v1alpha1')
images=json.loads((REPO/'deploy/releases/v0.5.13.json').read_text())['images']
create('SharedMemoryChannel',NAME,{'vmRef':ref(vm),'requestRef':ref(req),'pvcRef':ref(pvc),'lifecycle':'VM','sessions':1,'uid':107,'gid':107,'image':images['helper'],'workerImage':images['worker'],'hookImage':images['hook']},'vmweave.io/v1alpha1')
k('patch','vm',NAME,'-n',NS,'--type=merge','-p',json.dumps({'spec':{'runStrategy':'Always'}}))
print('GPU3 fresh profile, request, channel created and VM start requested')
