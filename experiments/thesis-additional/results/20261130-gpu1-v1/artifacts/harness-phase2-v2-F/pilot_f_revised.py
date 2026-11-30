"""Only run after explicit local review/adoption of qualified F server revision."""
import json,subprocess
from record import ROOT,run
import flyt_lifecycle,measure_e1,measure_service
from capture_generation import capture
from compress_outputs import compress
selection=json.loads((ROOT/'artifacts/flyt-cudnn-adoption.json').read_text());assert selection['adopted']
for block in range(3):
 c=flyt_lifecycle.start(ROOT/'raw'/f'pilot4-F-revised-generation-b{block}')
 try:
  subprocess.run(c['ssh']+['cd /tmp/flyt-test && rm -f libcublas.so.12 libcublasLt.so.12 libcudnn.so.9 && for lib in libcuda.so libcuda.so.1; do ln -sf cricket-client.so "$lib"; done'],check=True)
  if block==0:
   p,rc=run('f-revised-service-stage',['python3',str(ROOT/'scripts/stage_f_service.py')],timeout=600);assert rc==0
  obsdir=ROOT/'raw'/f'pilot4-observer-b{block:02d}-F-SHM';obs=subprocess.Popen(['python3',str(ROOT/'scripts/observe.py'),'--out',str(obsdir),'--seconds','1500','--interval','5','--vm','thesis-1130-f-vm'])
  try:
   r=measure_e1.measure('F-SHM',block,'pilot4',c,warmups={'nw':5,'lu':2,'srad':2,'sc':2});assert all(x['valid'] for x in r)
   assert measure_service.measure('F-SHM',block,'pilot4',c)
   capture(c,ROOT/'raw'/f'pilot4-F-post-b{block}','F-SHM')
  finally:
   (obsdir/'STOP').touch();obs.wait(timeout=30)
 finally:flyt_lifecycle.stop(ROOT/'raw'/f'pilot4-F-stop-b{block}')
 for p in (ROOT/'raw').glob(f'pilot4-E1-b{block:02d}-*'):compress(p)
 print('REVISED_F_PILOT_COMPLETE',block,flush=True)
(ROOT/'analysis/pilot4-F-execution-complete.json').write_text(json.dumps({'blocks':3,'F_revision':selection,'main_started':False},indent=2))
