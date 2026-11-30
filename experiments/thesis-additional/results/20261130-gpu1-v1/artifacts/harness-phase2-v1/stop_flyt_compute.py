import json,subprocess
from record import ROOT,run
s=json.loads((ROOT/'build/flyt-state.json').read_text());base=['kubectl','exec','-n',s['namespace'],'thesis-1130-f-backend','-c','server','--','sh','-c']
run('flyt-owned-client-stop',s['ssh']+['sudo pkill -f "^/tmp/flyt-test/flyt-client-manager$"; sudo ipcrm --all'],timeout=20)
run('flyt-owned-compute-stop',base+['pkill -f "^/opt/flyt-test/cricket-rpc-server "; pkill -f "^/opt/flyt-test/flyt-node-manager$"; pkill -f "^/opt/flyt-test/flyt-cluster-manager$"; sleep 1; echo quit | env CUDA_MPS_PIPE_DIRECTORY=/run/flyt-mps /opt/flyt-test/nvidia-cuda-mps-control; ipcrm --all'],timeout=30)
run('flyt-post-stop-gpu',['nvidia-smi','-i','3','--query-compute-apps=pid,process_name,used_gpu_memory','--format=csv'],timeout=20)
