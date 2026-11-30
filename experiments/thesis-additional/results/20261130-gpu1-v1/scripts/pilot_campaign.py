import json,subprocess,time,pathlib
from record import ROOT,run
from vm_lifecycle import start,halt
import flyt_lifecycle,measure_e1,measure_batch,measure_service
orders=[['N','F-SHM','P0'],['F-SHM','P0','N'],['P0','N','F-SHM']]
for block,order in enumerate(orders):
 for group in order:
  idle=subprocess.run(['nvidia-smi','-i','3','--query-compute-apps=pid,process_name,used_gpu_memory','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=20);assert idle.returncode==0 and not idle.stdout.strip(), 'GPU not idle before exclusive group: '+idle.stdout
  out=ROOT/'raw'/(f'pilot2-generation-b{block:02d}-{group}');c=None;obsdir=ROOT/'raw'/f'pilot2-observer-b{block:02d}-{group}';obs=None
  if group=='P0':
   c=start(out);subprocess.run(c['scp']+[str(ROOT/'build/guest'/x) for x in ['batch-probe-v2','sequence-v2.ptx','activity-probe']]+['ubuntu@'+c['ip']+':/tmp/thesis-guest/'],check=True)
   p,rc=run(f'pilot2-followup-smoke-b{block}',c['ssh']+['sudo env VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_KERNEL_BATCH=0 LD_LIBRARY_PATH=/opt/vmweave/lib /opt/vmweave/bin/guest-gpu-smoke 23 2'],timeout=30);assert rc==0
  elif group=='F-SHM':c=flyt_lifecycle.start(out)
  else:
   out.mkdir();(out/'identity.json').write_text(json.dumps({'kind':'native_new_process_per_workload','cpus':'32-39','gpu_uuid':measure_e1.GPU},indent=2))
  obs=subprocess.Popen(['python3',str(ROOT/'scripts/observe.py'),'--out',str(obsdir),'--seconds','1200','--interval','5','--vm','thesis-1130-f-vm' if group=='F-SHM' else 'thesis-1130-p-a'],stdout=subprocess.DEVNULL,stderr=(out/'observer-stderr.txt').open('w'))
  try:
   results=measure_e1.measure(group,block,'pilot2',c)
   if group=='P0':measure_batch.measure(block,'pilot2',c,duration=3,warm=1)
   if group in ['N','P0']:measure_service.measure(group,block,'pilot2',c)
  finally:
   if obsdir.exists():(obsdir/'STOP').touch()
   if obs:obs.wait(timeout=30)
   if group=='P0':halt(ROOT/'raw'/f'pilot2-stop-b{block:02d}-P0')
   elif group=='F-SHM':flyt_lifecycle.stop(ROOT/'raw'/f'pilot2-stop-b{block:02d}-F-SHM')
  print('PILOT2_GROUP_COMPLETE',block,group,flush=True)
 print('PILOT2_BLOCK_COMPLETE',block,flush=True)
(ROOT/'analysis/pilot2-execution-complete.json').write_text(json.dumps({'blocks':3,'main_measurement_started':False,'requires_analysis_and_protocol_freeze':True},indent=2))
