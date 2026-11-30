"""Resume only unmeasured F blocks with frozen probe and measurement functions."""
import pathlib,json,hashlib,datetime,subprocess
from record import ROOT
from prepare_vm import k,NS
import flyt_pair_lifecycle as flyt
from flyt_hostkey_watch import Watch
from interference_runner import trial
from capture_generation import capture
p=json.loads((ROOT/'protocol.json').read_text());assert p['version']=='phase2-v2-F'
for name in ['interference_runner.py','flyt_pair_lifecycle.py','prepare_flyt_pair_stack.py','start_flyt_pair.py']:
 assert (ROOT/'scripts'/name).read_bytes()==(ROOT/'artifacts/harness-phase2-v2-F'/name).read_bytes(),'Frozen measurement/preparation function changed: '+name
assert hashlib.sha256((ROOT/'build/guest/interference-probe').read_bytes()).hexdigest()==p['E4']['probe_sha256']
for block in [0,1]:
 files=list((ROOT/'raw').glob(f'main-E4-b{block:02d}-F-SHM-*/result.json'));assert len(files)==9 and all(json.loads(f.read_text())['valid'] for f in files)
assert not list((ROOT/'raw').glob('main-E4-b02-F-SHM-*'))
recovery=ROOT/'raw'/('E4-F-SSH-recovery-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));recovery.mkdir()
partial=ROOT/'raw/main-E4-generation-b02-F-SHM';partial.rename(recovery/partial.name)
(ROOT/'analysis/E4-F-resume.json').write_text(json.dumps({'original_failed_run':'raw/20261130T142038Z-E4-F-netbase-main-b796a4','cause_observed':'VM B SSH readiness timeout before block2 trials; exact SSH error was suppressed by original readiness loop.','preserved_preparation':str((recovery/partial.name).relative_to(ROOT)),'completed_F_blocks_preserved':[0,1],'resumed_blocks':[2,3,4],'same_measurement_functions_and_probe':True,'hostkey_monitor':'Runs during preparation only, verifies against two prior successful blocks, stops before timed trials.'},indent=2))
for block in range(2,5):
 assert not subprocess.check_output(['nvidia-smi','-i','3','--query-compute-apps=pid','--format=csv,noheader'],text=True).strip()
 out=ROOT/'raw'/f'main-E4-generation-b{block:02d}-F-SHM';out.mkdir();watch=Watch(out/'preparation-hostkey-observations');ca=cb=None
 try:
  try:ca=flyt.start('a',out/'A');cb=flyt.start('b',out/'B')
  finally:watch.close()
  for kind in ['compute','H2D','D2H']:
   for config in (['A','B','AB'] if block%2==0 else ['B','A','AB']):trial('F-SHM',block,kind,config,ca,cb,'main',duration=10)
  capture(ca,out/'post-A','F-SHM','thesis-1130-f-backend');capture(cb,out/'post-B','F-SHM','thesis-1130-f-b-backend')
  print('E4_BLOCK_COMPLETE main',block,'F-SHM',flush=True)
 finally:flyt.stop('a',out/'stop-A');flyt.stop('b',out/'stop-B')
(ROOT/'analysis/remaining-execution-complete.json').write_text(json.dumps({'E3_and_E4_execution_finished':True,'final_analysis_audit_cleanup_bundle_pending':True},indent=2))
