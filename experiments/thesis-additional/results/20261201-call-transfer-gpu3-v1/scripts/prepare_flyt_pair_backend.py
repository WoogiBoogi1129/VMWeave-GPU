import os
INSTANCE=os.environ.get("FLYT_INSTANCE","a")
STATE="flyt-state.json" if INSTANCE=="a" else "flyt-pair-b-state.json"
BACKEND="comm-1201-f-backend" if INSTANCE=="a" else "comm-1201-f-b-backend"
RUNTIME="/dev/shm/vmweave-call-transfer-20261201/flyt-runtime" if INSTANCE=="a" else "/dev/shm/vmweave-call-transfer-20261201/flyt-pair-b-runtime"
import json,pathlib
from prepare_vm import k,REPO,LABEL,NS
from record import ROOT
im=json.loads((REPO/'deploy/releases/v0.5.13.json').read_text())['images']['worker']
name=BACKEND
pod={'apiVersion':'v1','kind':'Pod','metadata':{'name':name,'namespace':NS,'labels':LABEL},'spec':{'nodeSelector':{'kubernetes.io/hostname':'gpu-4'},'runtimeClassName':'nvidia','automountServiceAccountToken':False,'restartPolicy':'Never','terminationGracePeriodSeconds':5,'containers':[{'name':'server','image':im,'command':['bash','-ec','cp -a /runtime/offline-deps/usr/. /usr/ && cp -a /runtime/offline-deps/etc/. /etc/ && (getent passwd _rpc >/dev/null || useradd --system --no-create-home _rpc) && mkdir -p /run/rpcbind && mkdir -p /opt/flyt-test && cp /runtime/cricket* /runtime/flyt-* /runtime/libtirpc* /runtime/nvidia-* /opt/flyt-test/ && touch /tmp/backend-ready && sleep infinity'],'env':[{'name':'NVIDIA_VISIBLE_DEVICES','value':'k8s.device-plugin.nvidia.com/gpu=GPU-1b4de6a0-88ae-4004-98b9-035906a2473f'},{'name':'CUDA_VISIBLE_DEVICES','value':'GPU-1b4de6a0-88ae-4004-98b9-035906a2473f'}],'resources':{'requests':{'cpu':'1','memory':'1Gi'}},'volumeMounts':[{'name':'runtime','mountPath':'/runtime','readOnly':False}]},{'name':'mongo','image':'docker.io/library/mongo@sha256:c53852c00c23ca9f23fc39690350ffa9a80e3642fe8f96879726d8da0abe80a7','command':['mongod','--bind_ip','127.0.0.1','--port','28025','--dbpath','/data/db'],'volumeMounts':[{'name':'mongo','mountPath':'/data/db'}]}],'volumes':[{'name':'runtime','hostPath':{'path':RUNTIME,'type':'Directory'}},{'name':'mongo','emptyDir':{}}]}}
(ROOT/('build/flyt-pair-'+INSTANCE+'-backend.json')).write_text(json.dumps(pod,indent=2));x=k('create','-f','-','-o','json',obj=pod)
with (ROOT/'build/owned.jsonl').open('a') as f:f.write(json.dumps({'kind':'Pod','name':name,'namespace':NS,'uid':x['metadata']['uid']})+'\n')
print('Prepared F-SHM candidate backend; no FLYT GPU execution yet, no HAMi injection requested')
