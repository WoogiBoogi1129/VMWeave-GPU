"""Wait for the one existing pilot process, then qualify only on the released GPU."""
import os,time,json,subprocess
from record import ROOT,run
from compress_outputs import compress
pid=2463953
while True:
 try:os.kill(pid,0)
 except ProcessLookupError:break
 time.sleep(10)
assert (ROOT/'analysis/pilot2-execution-complete.json').exists(),'Pilot failed; no GPU qualification automatically started'
for p in (ROOT/'raw').glob('*E1-*/result.json'):
 if list(p.parent.glob('output-*.bin')):compress(p.parent)
for script in ['qualify_flyt_file_module.py','qualify_flyt_cudnn_candidate.py','qualify_active_stop.py']:
 p,rc=run('queued-'+script[:-3],['python3',str(ROOT/'scripts'/script)],timeout=1800)
 if rc:raise RuntimeError('Qualification infrastructure failed: '+p.name)
(ROOT/'analysis/extra-qualification-complete.json').write_text(json.dumps({'requires_review':True,'main_started':False}))
