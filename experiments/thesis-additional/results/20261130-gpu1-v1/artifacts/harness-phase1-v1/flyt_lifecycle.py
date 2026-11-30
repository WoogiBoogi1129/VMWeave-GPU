import json,time,subprocess,pathlib
from record import ROOT,run
from prepare_vm import k,NS
VM='thesis-1130-f-vm';POD='thesis-1130-f-backend'
def stop(out):
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=False);t=time.monotonic_ns();k('patch','vm',VM,'-n',NS,'--type=merge','-p','{"spec":{"runStrategy":"Halted"}}')
 # Pod deletion kills only this experiment's FLYT/MPS container processes.
 k('delete','pod',POD,'-n',NS,'--ignore-not-found','--wait=true','--timeout=60s')
 for _ in range(120):
  v=k('get','vmi',VM,'-n',NS,'--ignore-not-found','-o','json')
  if not isinstance(v,dict):break
  time.sleep(1)
 else:raise TimeoutError('F VM stop')
 (out/'result.json').write_text(json.dumps({'complete':True,'request_ns':t,'complete_observed_ns':time.monotonic_ns(),'GPU_cleanup_requires_NVML_evidence':True},indent=2))
 run('flyt-stop-gpu-state',['nvidia-smi','-i','3','--query-compute-apps=pid,process_name,used_gpu_memory','--format=csv'],timeout=20)
def start(out):
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=False);t=time.monotonic_ns()
 p,rc=run('flyt-backend-fresh', ['python3',str(ROOT/'scripts/prepare_flyt_backend_v4.py')],timeout=60);assert rc==0
 k('patch','vm',VM,'-n',NS,'--type=merge','-p','{"spec":{"runStrategy":"Always"}}')
 for _ in range(150):
  v=k('get','vmi',VM,'-n',NS,'--ignore-not-found','-o','json')
  if isinstance(v,dict) and v.get('status',{}).get('phase')=='Running':break
  time.sleep(2)
 else:raise TimeoutError('F VM start')
 for script in ['prepare_flyt_stack.py','start_flyt.py']:
  p,rc=run('flyt-generation-'+script[:-3],['python3',str(ROOT/'scripts'/script)],timeout=300);assert rc==0
 s=json.loads((ROOT/'build/flyt-state.json').read_text());s.update(start_ns=t,ready_ns=time.monotonic_ns());q=subprocess.run(['kubectl','exec','-n',NS,POD,'-c','server','--','sh','-c','env | sort; sha256sum /opt/flyt-test/cricket-rpc-server /opt/flyt-test/libtirpc.so.3; ps -ef'],capture_output=True,text=True,timeout=30);(out/'backend-runtime.txt').write_text(q.stdout+q.stderr);(out/'identity.json').write_text(json.dumps(s,indent=2));return s
