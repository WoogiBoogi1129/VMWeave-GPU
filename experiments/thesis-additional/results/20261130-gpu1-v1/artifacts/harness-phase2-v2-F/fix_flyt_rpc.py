import json,subprocess
from record import ROOT,run
s=json.loads((ROOT/'build/flyt-state.json').read_text());base=['kubectl','exec','-n',s['namespace'],'thesis-1130-f-backend','-c','server','--']
for source in ['/etc/services','/etc/protocols']:
 run('flyt-rpc-database-copy',['kubectl','cp',source,s['namespace']+'/thesis-1130-f-backend:'+source,'-c','server'],timeout=20)
run('flyt-owned-client-stop',s['ssh']+['sudo pkill -f "^/tmp/flyt-test/flyt-client-manager$"; sudo ipcrm --all'],timeout=20)
run('flyt-owned-stack-stop',base+['sh','-c','pkill -f "^/opt/flyt-test/cricket-rpc-server "; pkill -f "^/opt/flyt-test/flyt-node-manager$"; pkill -f "^/opt/flyt-test/flyt-cluster-manager$"; kill 422; ipcrm --all; rm -f /tmp/flyt-frontend-socket; rpcbind'],timeout=20)
# MPS stays owned and running; managers now register RPC after protocol databases exist.
env='env -u LD_PRELOAD CUDA_VISIBLE_DEVICES='+s['gpu_uuid']+' CUDA_MPS_PIPE_DIRECTORY=/run/flyt-mps CUDA_MPS_LOG_DIRECTORY=/tmp/flyt-mps-log LD_LIBRARY_PATH=/opt/flyt-test:/usr/local/cuda/lib64 RUST_LOG=debug '
for name in ['cluster','node']:
 run('flyt-'+name+'-rpcfix-start',base+['sh','-c','nohup '+env+'/opt/flyt-test/flyt-'+name+'-manager > /tmp/'+name+'-rpcfix.log 2>&1 < /dev/null &'],timeout=20)
 import time;time.sleep(2)
run('flyt-client-rpcfix-start',s['ssh']+['sudo sh -c "nohup env RUST_LOG=debug /tmp/flyt-test/flyt-client-manager > /tmp/flyt-test/manager-rpcfix.log 2>&1 < /dev/null &"'],timeout=20)
