import json,pathlib,subprocess,time,secrets,shlex
from prepare_vm import k,NS,PRIVATE
from record import ROOT
state=json.loads((ROOT/'build/flyt-state.json').read_text());POD='thesis-1130-f-backend';VM=state['vm']
def ex(code,input=None):
 return subprocess.check_output(['kubectl','exec','-i','-n',NS,POD,'-c','server','--','sh','-ec',code],input=input,text=True)
for _ in range(90):
 p=k('get','pod',POD,'-n',NS,'-o','json')
 if p.get('status',{}).get('phase')=='Running':
  r=subprocess.run(['kubectl','exec','-n',NS,POD,'-c','server','--','test','-f','/tmp/backend-ready'],capture_output=True)
  if r.returncode==0:break
 time.sleep(2)
else:raise RuntimeError('FLYT backend readiness timeout')
v=k('get','vmi',VM,'-n',NS,'-o','json');assert v['status']['phase']=='Running';ip=v['status']['interfaces'][0]['ipAddress'];server=p['status']['podIP'];state.update(ip=ip,server_ip=server,vmi_uid=v['metadata']['uid'],backend_uid=p['metadata']['uid'])
opts=['-i',str(PRIVATE/'guest-key'),'-o','BatchMode=yes','-o','ConnectTimeout=5','-o','StrictHostKeyChecking=accept-new','-o','UserKnownHostsFile='+str(PRIVATE/'flyt-known-hosts')];ssh=['ssh',*opts,'ubuntu@'+ip];scp=['scp',*opts]
for _ in range(60):
 if subprocess.run(ssh+['true'],capture_output=True).returncode==0:break
 time.sleep(2)
else:raise RuntimeError('FLYT VM SSH timeout')
secret=secrets.token_hex(20)
js='db.getSiblingDB("admin").createUser('+json.dumps({'user':'thesis','pwd':secret,'roles':[{'role':'root','db':'admin'}]})+');\n'+'db.getSiblingDB("thesis").vm_required_resources.insertOne('+json.dumps({'vm_ip':ip,'host_ip':server,'compute_units':188,'memory':8192})+');\n'
subprocess.run(['kubectl','exec','-i','-n',NS,POD,'-c','mongo','--','mongosh','--quiet','--port','28025'],input=js,text=True,stdout=subprocess.DEVNULL,check=True)
cluster=f'[vm-resource-db]\nhost="127.0.0.1"\nport=28025\nuser="thesis"\npassword="{secret}"\ndbname="thesis"\n[ports]\nnode=12401\nclient=12402\n[virt-server-auto-deallocate]\nenabled=false\ngrace-period=60\n[ipc]\nmqueue-path="/tmp/flyt-rmgr-queue"\nfrontend-socket="/tmp/flyt-frontend-socket"\n[migration]\nckp-path="/tmp/flyt-ckp-path"\n'
node=f'[resource-manager]\naddress="{server}"\nport=12401\n[virt-server]\nprogram-path="/opt/flyt-test/cricket-rpc-server"\nthread-mode=0\n[ipc]\nmqueue-path="/tmp/flyt-servernode-queue"\n'
for path,data in {'/home/armaan/Work/SYNERG/Puru_Flyt/flyt_src/flyt/configs/cluster-mgr-config.toml':cluster,'/home/ub-11/Armaan_Puru_Flyt/flyt_src/flyt/configs/servnode-config.toml':node}.items():ex('mkdir -p '+shlex.quote(str(pathlib.Path(path).parent))+'; cat > '+shlex.quote(path),data)
ex('ln -s /runtime/shm/'+state['aid']+'/channel /dev/shm/ivshmem-0-ub11.dat; mkdir -p /run/flyt-mps /tmp/flyt-mps-log; rpcbind')
# Manager launch is deferred until P qualification stops using the GPU.
state.update(ssh=ssh,scp=scp,gpu_uuid='GPU-1b4de6a0-88ae-4004-98b9-035906a2473f',quota_mib=8192,hami=False)
subprocess.run(ssh+['mkdir -p /tmp/flyt-test'],check=True)
d=pathlib.Path('/tmp/vmweave-thesis-20261130/flyt-runtime');subprocess.run(scp+[str(d/n) for n in ['cricket-client.so','libtirpc.so.3','flyt-client-manager']]+[str(ROOT/'build/cuda-libs/libcudart.so.12'),'ubuntu@'+ip+':/tmp/flyt-test/'],check=True)
client=f'[resource-manager]\naddress="{server}"\nport=12402\n[vcuda-client]\nprocess-monitor-period=60\n[ipc]\nmqueue-path="/tmp/flyt-client-mgr"\n'
subprocess.run(ssh+['sudo mkdir -p /home/vm/flyt_src/flyt/configs /usr/local/cuda/lib64; sudo cp /tmp/flyt-test/libcudart.so.12 /usr/local/cuda/lib64/libcudarto.so; sudo tee /home/vm/flyt_src/flyt/configs/client-mgr.toml >/dev/null'],input=client,text=True,check=True)
subprocess.run(ssh+['cd /tmp/flyt-test && rm -f libcudnn.so.9 libcublas.so.12 libcublasLt.so.12 && for lib in libcudart.so.12 libcuda.so libcuda.so.1; do ln -sf cricket-client.so "$lib"; done'],check=True)
expected=__import__('hashlib').sha256((d/'cricket-client.so').read_bytes()).hexdigest();observed=subprocess.check_output(ssh+['sha256sum /tmp/flyt-test/cricket-client.so'],text=True);assert observed.split()[0]==expected
subprocess.run(ssh+['sudo fstrim -v /'],check=True)
state['guest_client_sha256_verified']=expected
(ROOT/'build/flyt-state.json').write_text(json.dumps(state,indent=2));print(json.dumps({'status':'configured_not_started','vm_ip':ip,'backend_ip':server,'data_transport_candidate':'SHM','hami':False,'credentials':'ephemeral database password only inside own Pod; not collected'}))
