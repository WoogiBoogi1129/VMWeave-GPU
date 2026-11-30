"""Preserve first failed E4 preparation; qualify rebuilt shared-runtime probe."""
import pathlib,json,datetime,hashlib
from record import ROOT,run
from quota_hostkey_watch import Watch
out=ROOT/'raw'/('E4-preparation-repair-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));out.mkdir()
assert (ROOT/'analysis/main-E3-execution-complete.json').exists()
assert not list((ROOT/'raw').glob('main-E4-b*'))
moved=[]
for p in sorted((ROOT/'raw').glob('qualification-E4-*')):
 assert p.is_dir();target=out/p.name;p.rename(target);moved.append({'old':str(p.relative_to(ROOT)),'preserved':str(target.relative_to(ROOT))})
note={'cause':'E4 probe linked static CUDA runtime: cudaMalloc returned35 before READY. Rebuilt same source with nvcc --cudart shared to enable guest API interposition. No E4 main cells existed.','first_failed_run':'raw/20261130T121126Z-remaining-e4_campaign-qualification-b3bf17','prior_executable':'artifacts/e4-before-shared-runtime-fix/interference-probe-static-cudart','new_probe_sha256':hashlib.sha256((ROOT/'build/guest/interference-probe').read_bytes()).hexdigest(),'preserved_paths':moved,'other_issue':'quota VM recreation changed SSH host keys; pins updated to the explicitly recreated VM identities, analysis/E4-recreated-VM-hostkeys.json.','measurement_scope':'E4 only, before qualification and freeze; phase1 and E3 measurement scripts unchanged.'}
(ROOT/'analysis/E4-preparation-repair.json').write_text(json.dumps(note,indent=2))
watch=Watch(out/'verified-hostkey-reconciliation')
try:
 for name,args,timeout in [('e4_campaign.py',['qualification','P0','F-SHM'],3600),('freeze_e4.py',['P0','F-SHM'],120),('e4_campaign.py',['main','P0','F-SHM'],10800)]:
  p,rc=run('E4-repaired-'+args[0],['python3',str(ROOT/'scripts'/name)]+args,timeout=timeout)
  if rc:raise RuntimeError('E4 stopped; retain failure and diagnose: '+p.name)
finally:watch.close()
(ROOT/'analysis/remaining-execution-complete.json').write_text(json.dumps({'E3_and_E4_execution_finished':True,'final_analysis_audit_cleanup_bundle_pending':True},indent=2))
