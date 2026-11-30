#!/usr/bin/env python3
import json,pathlib,subprocess,sys,time,os
from record import ROOT,run
REPO=pathlib.Path('/home/ubuntu/taeuk/.worktrees/thesis-20261130');NS='vmweave-test-a';NAME='thesis-1130-p-a';GPU='GPU-772181af-05a4-0c24-de59-8487bd37c142';BASE=pathlib.Path('/tmp/vmweave-thesis-20261130');PRIVATE=pathlib.Path('/home/ubuntu/taeuk/thesis-experiments-private/20261130-gpu1-v1');LABEL={'vmweave.io/experiment':'thesis-20261130-gpu1-v1'}
def k(*a,obj=None):
 r=subprocess.run(['kubectl','--request-timeout=20s',*a],input=json.dumps(obj) if obj is not None else None,text=True,capture_output=True)
 if r.returncode:raise RuntimeError(r.stderr)
 return json.loads(r.stdout) if r.stdout.strip().startswith('{') else r.stdout

def create(kind,name,spec,api='v1',cluster=False):
 meta={'name':name,'labels':LABEL}
 if not cluster:meta['namespace']=NS
 ob={'apiVersion':api,'kind':kind,'metadata':meta,'spec':spec}
 (ROOT/'build'/(name+'-'+kind+'.json')).write_text(json.dumps(ob,indent=2))
 d=k('create','-f','-','-o','json',obj=ob)
 with (ROOT/'build/owned.jsonl').open('a') as f:f.write(json.dumps({'kind':kind,'name':name,'namespace':None if cluster else NS,'uid':d['metadata']['uid']})+'\n')
 return d

def ref(x):return {k:x['metadata'][k] for k in ['name','uid']}
if __name__=='__main__':
 PRIVATE.mkdir(parents=True,exist_ok=True);PRIVATE.chmod(0o700)
 key=PRIVATE/'guest-key'
 if not key.exists():subprocess.run(['ssh-keygen','-q','-t','ed25519','-N','','-f',str(key)],check=True)
 pub=key.with_suffix('.pub').read_text().strip()
 images=json.loads((REPO/'deploy/releases/v0.5.13.json').read_text())['images']
 for dr in [BASE,BASE/'root',BASE/'shm']:dr.chmod(0o777)
 (BASE/'root/disk.qcow2').chmod(0o666)
 for suffix,size in [('root','16Gi'),('shm','1Gi')]:
  name=NAME+'-'+suffix
  create('PersistentVolume',name,{'capacity':{'storage':size},'volumeMode':'Filesystem','accessModes':['ReadWriteOnce'],'persistentVolumeReclaimPolicy':'Retain','storageClassName':'','claimRef':{'namespace':NS,'name':name},'local':{'path':str(BASE/suffix)},'nodeAffinity':{'required':{'nodeSelectorTerms':[{'matchExpressions':[{'key':'kubernetes.io/hostname','operator':'In','values':['gpu-4']}]}]}}},cluster=True)
  create('PersistentVolumeClaim',name,{'accessModes':['ReadWriteOnce'],'volumeMode':'Filesystem','storageClassName':'','volumeName':name,'resources':{'requests':{'storage':size}}})
 profile=create('GPUProfile',NAME,{'approved':True,'backend':'hami','nodeName':'gpu-4','gpuUUID':GPU,'cores':100,'memoryMiB':8192,'maxClients':1,'hamiNamespace':'kube-system','schedulerName':'hami-scheduler','runtimeClass':'nvidia','workerImage':images['worker']},'vmweave.io/v1alpha1')
 cloud='#cloud-config\nusers:\n  - name: ubuntu\n    sudo: ALL=(ALL) NOPASSWD:ALL\n    shell: /bin/bash\n    ssh_authorized_keys:\n      - '+pub+'\nssh_pwauth: false\n'
 vm=create('VirtualMachine',NAME,{'runStrategy':'Halted','template':{'metadata':{'labels':LABEL},'spec':{'nodeSelector':{'kubernetes.io/hostname':'gpu-4'},'domain':{'cpu':{'cores':8},'resources':{'requests':{'memory':'16Gi'}},'devices':{'disks':[{'name':'root','disk':{'bus':'virtio'}},{'name':'cloudinit','disk':{'bus':'virtio'}}],'interfaces':[{'name':'default','masquerade':{}}]}},'networks':[{'name':'default','pod':{}}],'volumes':[{'name':'root','persistentVolumeClaim':{'claimName':NAME+'-root'}},{'name':'cloudinit','cloudInitNoCloud':{'userData':cloud}}]}}},'kubevirt.io/v1')
 pvc=k('get','pvc',NAME+'-shm','-n',NS,'-o','json')
 req=create('GPURequest',NAME,{'vmRef':ref(vm),'profileRef':ref(profile),'count':1,'compute':100,'memory':'8192Mi'},'vmweave.io/v1alpha1')
 channel=create('SharedMemoryChannel',NAME,{'vmRef':ref(vm),'requestRef':ref(req),'pvcRef':ref(pvc),'lifecycle':'VM','sessions':1,'uid':107,'gid':107,'image':images['helper'],'workerImage':images['worker'],'hookImage':images['hook']},'vmweave.io/v1alpha1')
 print(json.dumps({'name':NAME,'namespace':NS,'channel_uid':channel['metadata']['uid'],'status':'created_halted'}))
