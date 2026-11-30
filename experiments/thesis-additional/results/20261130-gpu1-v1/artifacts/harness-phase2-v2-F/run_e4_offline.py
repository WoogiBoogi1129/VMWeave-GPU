"""Retain valid P qualification; retry only F preparation with cached packages."""
import pathlib,json,datetime
from record import ROOT,run
from quota_hostkey_watch import Watch
out=ROOT/'raw'/('E4-offline-preparation-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));out.mkdir()
assert len(list((ROOT/'raw').glob('qualification-E4-b00-P0-*/result.json')))==9
assert not list((ROOT/'raw').glob('main-E4-b*'))
moved=[]
for p in sorted((ROOT/'raw').glob('qualification-E4-*-F-SHM*')):
 target=out/p.name;p.rename(target);moved.append({'old':str(p.relative_to(ROOT)),'preserved':str(target.relative_to(ROOT))})
(ROOT/'analysis/E4-offline-preparation.json').write_text(json.dumps({'cause':'Ubuntu archive/security HTTP downloads timed out in F backend startup; host HTTPS also timed out. No F workload started.','dependency_evidence':'artifacts/flyt-offline-dependencies.json','selected_image_test':'raw/20261130T132654Z-verify-FLYT-offline-dependencies-in-selected-worker-image-c89058','valid_P_qualification_preserved':True,'failed_F_preparation_paths':moved,'scope':'E4 F-SHM only before its qualification and freeze. Selected FLYT server/client binaries unchanged.'},indent=2))
watch=Watch(out/'verified-hostkey-reconciliation')
try:
 for name,args,timeout in [('e4_campaign.py',['qualification','F-SHM'],3600),('freeze_e4.py',['P0','F-SHM'],120),('e4_campaign.py',['main','P0','F-SHM'],10800)]:
  p,rc=run('E4-offline-'+args[0],['python3',str(ROOT/'scripts'/name)]+args,timeout=timeout)
  if rc:raise RuntimeError('E4 stopped; retained run '+p.name)
finally:watch.close()
(ROOT/'analysis/remaining-execution-complete.json').write_text(json.dumps({'E3_and_E4_execution_finished':True,'final_analysis_audit_cleanup_bundle_pending':True},indent=2))
