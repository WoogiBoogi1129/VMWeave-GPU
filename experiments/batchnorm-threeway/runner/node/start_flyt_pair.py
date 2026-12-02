import os
INSTANCE=os.environ.get("FLYT_INSTANCE","a")
STATE="flyt-state.json" if INSTANCE=="a" else "flyt-pair-b-state.json"
BACKEND="comm-1201-f-backend" if INSTANCE=="a" else "comm-1201-f-b-backend"
RUNTIME="/dev/shm/vmweave-call-transfer-20261201/flyt-runtime" if INSTANCE=="a" else "/dev/shm/vmweave-call-transfer-20261201/flyt-pair-b-runtime"
import subprocess,json,time
from record import ROOT,run
s=json.loads((ROOT/('build/'+STATE)).read_text());ns=s['namespace'];pod=BACKEND
base=['kubectl','exec','-n',ns,pod,'-c','server','--','sh','-ec']
env='env -u LD_PRELOAD CUDA_VISIBLE_DEVICES='+s['gpu_uuid']+' CUDA_MPS_PIPE_DIRECTORY=/run/flyt-mps CUDA_MPS_LOG_DIRECTORY=/tmp/flyt-mps-log LD_LIBRARY_PATH=/opt/flyt-test:/usr/local/cuda/lib64 RUST_LOG=debug '
# Install only inside this trial backend/VM, before a virt-server exists.
with (ROOT/'build/server/cpu/cricket-rpc-server').open('rb') as f:
 subprocess.run(['kubectl','exec','-i','-n',ns,pod,'-c','server','--','sh','-ec','cat > /opt/flyt-test/bn-server && chmod 755 /opt/flyt-test/bn-server && mv /opt/flyt-test/bn-server /opt/flyt-test/cricket-rpc-server'],stdin=f,check=True)
subprocess.run(s['scp']+[str(ROOT/'build/client/cpu/cricket-client.so'),'ubuntu@'+s['ip']+':/tmp/flyt-test/cricket-client.so'],check=True)
if os.environ.get('FLYT_TRACE_BATCHNORM'):env += 'FLYT_TRACE_BATCHNORM=1 '
steps=[('flyt-library-links','ln -sf /usr/lib/x86_64-linux-gnu/libcuda.so.1 /opt/flyt-test/libcuda.so; ln -sf /usr/lib/x86_64-linux-gnu/libnvidia-ml.so.1 /opt/flyt-test/libnvidia-ml.so'),('flyt-mps-start',env+'/opt/flyt-test/nvidia-cuda-mps-control -d')]
for name,cmd in steps:
 p,rc=run(name,base+[cmd],timeout=30)
 if rc:raise RuntimeError(name)
for name in ['cluster','node']:
 p,rc=run('flyt-'+name+'-start',base+['nohup '+env+'/opt/flyt-test/flyt-'+name+'-manager > /tmp/'+name+'.log 2>&1 < /dev/null &'],timeout=20)
 time.sleep(2)
p,rc=run('flyt-client-start',s['ssh']+['sudo sh -c "nohup env RUST_LOG=debug /tmp/flyt-test/flyt-client-manager > /tmp/flyt-test/manager.log 2>&1 < /dev/null &"'],timeout=20)
p,rc=run('flyt-start-diagnostic',base+['cat /tmp/cluster.log /tmp/node.log; rpcinfo -p 127.0.0.1; ps -ef'],timeout=20)
if rc:raise RuntimeError('FLYT RPC readiness diagnostic failed; see '+p.name)
subprocess.run(s['scp']+[str(ROOT/'build/rodinia'/x) for x in ['nw','lu','srad','sc']]+['ubuntu@'+s['ip']+':/tmp/flyt-test/'],check=True)
