"""Rebind the stopped GPU3 experiment VM to the image used by the GPU2 rollout."""
from record import ROOT
from prepare_vm import k, NS
import json
d=ROOT/'raw/rebind-lab'
d.mkdir()
def save(name,obj):
    (d/(name+'.json')).write_text(json.dumps(obj,indent=2))
def get(kind,name):
    return k('get',kind,name,'-n',NS,'-o','json')
def create(old,name,spec):
    obj={key:old[key] for key in ['apiVersion','kind']}
    obj.update(metadata=dict(namespace=NS,name=name,labels=old['metadata']['labels']),spec=spec)
    new=k('create','-f','-','-o','json',obj=obj);save('new-'+new['kind'],new);return new
def ref(o):return {key:o['metadata'][key] for key in ['name','uid']}
name='bn-threeway-p';newname=name+'-v0515'
vm=get('vm',name);old=get('sharedmemorychannel',name)
assert vm['spec']['runStrategy']=='Halted' and old['status']['phase']=='Stopped'
assert not k('get','vmi',name,'-n',NS,'--ignore-not-found','-o','name')
request=get('gpurequest',old['spec']['requestRef']['name'])
profile=get('gpuprofile',request['spec']['profileRef']['name'])
for o in [vm,old,request,profile]:save('before-'+o['kind'],o)
images=json.loads((ROOT.parents[1]/'reports/cnn-release-0515/v0.5.15/images.json').read_text())['images']
assert profile['spec']['workerImage']==old['spec']['workerImage']
p=create(profile,newname,{**profile['spec'],'workerImage':images['worker']})
q=create(request,newname,{**request['spec'],'profileRef':ref(p)})
assert get('sharedmemorychannel',name)['metadata']['uid']==old['metadata']['uid']
k('delete','sharedmemorychannel',name,'-n',NS,'--wait=true','--timeout=180s')
ch=create(old,name,{**old['spec'],'requestRef':ref(q),'workerImage':images['worker'],'image':images['helper'],'hookImage':images['hook']})
ops=[dict(op='test',path='/metadata/uid',value=vm['metadata']['uid']),dict(op='test',path='/spec/runStrategy',value='Halted'),dict(op='test',path='/spec/template/metadata/annotations/vmweave.io~1shm-channel-uid',value=old['metadata']['uid'])]
for key in ['vmweave.io/shm-channel','vmweave.io/shm-channel-uid','vmweave.io/shm-allocation','vmweave.io/shm-generation','hooks.kubevirt.io/hookSidecars']:
    ops.append(dict(op='remove',path='/spec/template/metadata/annotations/'+key.replace('/','~1')))
k('patch','vm',name,'-n',NS,'--type=json','-p',json.dumps(ops))
save('result',dict(worker=images['worker'],old=ref(old),new=ref(ch)))
