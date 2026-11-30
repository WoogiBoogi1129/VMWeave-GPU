"""Execute the frozen phase-1 protocol; preserve every measured cell and failure."""
import json,subprocess,time,pathlib,threading,queue,hashlib,traceback
from record import ROOT,run
from vm_lifecycle import start,halt,snapshot
import flyt_lifecycle,measure_e1,measure_batch,measure_service
from capture_generation import capture
from compress_outputs import compress
from active_lifecycle import active_stop
protocol=json.loads((ROOT/'protocol.json').read_text());assert protocol['frozen'] and protocol['phase1']['blocks']==10
protocol_hash=hashlib.sha256((ROOT/'protocol.json').read_bytes()).hexdigest()
orders=[['N','F-SHM','P0'],['F-SHM','P0','N'],['P0','N','F-SHM']]
def smoke(c,block):
 p,rc=run(f'main-followup-smoke-b{block}',c['ssh']+['sudo env VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_KERNEL_BATCH=0 LD_LIBRARY_PATH=/opt/vmweave/lib /opt/vmweave/bin/guest-gpu-smoke 23 2'],timeout=40)
 result={'block':block,'run_id':p.name,'passed':rc==0,'identity':c,'protocol_sha256':protocol_hash}
 (ROOT/'raw'/f'main-followup-b{block}.json').write_text(json.dumps(result,indent=2));assert rc==0
 return result
for block in range(10):
 for group in orders[block%3]:
  marker=ROOT/'raw'/f'main-generation-b{block:02d}-{group}'/'group-complete.json'
  if marker.exists():
   previous=json.loads(marker.read_text());assert previous['protocol_sha256']==protocol_hash;print('RESUME_SKIP_COMPLETE',block,group,flush=True);continue
  idle=subprocess.run(['nvidia-smi','-i','3','--query-compute-apps=pid,process_name,used_gpu_memory','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=20);assert idle.returncode==0 and not idle.stdout.strip(), 'GPU not idle: '+idle.stdout
  out=ROOT/'raw'/f'main-generation-b{block:02d}-{group}';c=None;obsdir=ROOT/'raw'/f'main-observer-b{block:02d}-{group}';obs=None
  if group=='P0':
   c=start(out);subprocess.run(c['scp']+[str(ROOT/'build/guest'/x) for x in ['batch-probe-v2','sequence-v2.ptx','activity-probe']]+['ubuntu@'+c['ip']+':/tmp/thesis-guest/'],check=True);smoke(c,block)
  elif group=='F-SHM':c=flyt_lifecycle.start(out)
  else:
   out.mkdir();(out/'identity.json').write_text(json.dumps({'kind':'native_new_process_per_workload','cpus':'32-39','gpu_uuid':measure_e1.GPU,'protocol_sha256':protocol_hash},indent=2))
  obs=subprocess.Popen(['python3',str(ROOT/'scripts/observe.py'),'--out',str(obsdir),'--seconds','1800','--interval','5','--vm','thesis-1130-f-vm' if group=='F-SHM' else 'thesis-1130-p-a'],stdout=subprocess.DEVNULL,stderr=(out/'observer-stderr.txt').open('w'))
  try:
   jobs=[('E1',lambda:measure_e1.measure(group,block,'main',c,warmups=protocol['phase1']['E1'].get('warmups_by_workload')))]
   if group=='P0':jobs.append(('E5b',lambda:measure_batch.measure(block,'main',c,duration=protocol['phase1']['E5b']['measurement_s'],warm=protocol['phase1']['E5b']['warmup_s'])))
   if group in protocol['phase1']['E2']['groups']:jobs.append(('E2',lambda:measure_service.measure(group,block,'main',c,loads=[tuple(x) for x in protocol['phase1']['E2']['loads_rps_and_requests']])))
   for experiment,job in jobs:
    try:job()
    except Exception as exc:
     (out/(experiment+'-failure.json')).write_text(json.dumps({'experiment':experiment,'group':group,'block':block,'error':str(exc),'traceback':traceback.format_exc(),'no_automatic_retry':True,'preserve_partial_raw':True},indent=2))
     print('MAIN_EXPERIMENT_FAILURE',block,group,experiment,str(exc),flush=True)

  finally:
   if c:
    try:capture(c,out/'post-workload',group)
    except Exception as exc:(out/'capture-failure.json').write_text(json.dumps({'error':str(exc),'traceback':traceback.format_exc()}))
   if obsdir.exists():(obsdir/'STOP').touch()
   if obs:obs.wait(timeout=30)
   if group=='P0':
    if block%2:active_stop(c,block,'main',protocol_hash)
    else:
     stopdir=ROOT/'raw'/f'main-E5a-normal-b{block:02d}';result=halt(stopdir);(stopdir/'context.json').write_text(json.dumps({'experiment':'E5a','stage':'main','block':block,'mode':'normal','identity':c,'followup_block':block+1,'protocol_sha256':protocol_hash},indent=2))
   elif group=='F-SHM':flyt_lifecycle.stop(ROOT/'raw'/f'main-stop-b{block:02d}-F-SHM')
  for folder in (ROOT/'raw').glob(f'main-E1-b{block:02d}-{group}-*'):compress(folder)
  marker.write_text(json.dumps({'block':block,'group':group,'protocol_sha256':protocol_hash,'execution_finished':True,'requires_validity_review':True},indent=2))
  (ROOT/'analysis/main-execution-progress.json').write_text(json.dumps({'completed_groups':[str(p.parent.relative_to(ROOT)) for p in sorted((ROOT/'raw').glob('main-generation-*/group-complete.json'))],'protocol_sha256':protocol_hash,'main_finished':False},indent=2))
  print('MAIN_GROUP_COMPLETE',block,group,flush=True)
 print('MAIN_BLOCK_COMPLETE',block,flush=True)
c=start(ROOT/'raw/main-final-followup-generation');smoke(c,10);halt(ROOT/'raw/main-final-followup-stop')
(ROOT/'analysis/main-phase1-execution-complete.json').write_text(json.dumps({'blocks':10,'protocol_sha256':protocol_hash,'requires_analysis':True},indent=2))
