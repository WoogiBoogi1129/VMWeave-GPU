"""Wait for completed P main, then qualify corrected F and run independent F blocks."""
import time,json,pathlib,datetime,hashlib
from record import ROOT,run
deadline=time.monotonic()+7200
while not (ROOT/'analysis/E4-P0-execution-complete.json').exists():
 if time.monotonic()>deadline:raise TimeoutError('P main completion not observed; no overlapping GPU launch')
 time.sleep(5)
out=ROOT/'raw'/('E4-F-netbase-recovery-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));out.mkdir();moved=[]
for p in sorted((ROOT/'raw').glob('qualification-E4-*-F-SHM*')):
 target=out/p.name;p.rename(target);moved.append({'old':str(p.relative_to(ROOT)),'preserved':str(target.relative_to(ROOT))})
(out/'preservation-manifest.json').write_text(json.dumps({'failed_attempt':'raw/20261130T132723Z-E4-offline-qualification-a56bb8','paths':moved,'diagnosis':'analysis/F-portmapper-offline-diagnosis.json'},indent=2))
for name,args,timeout in [('e4_campaign.py',['qualification','F-SHM'],3600),('freeze_E4_F_after_P.py',[],120),('e4_campaign.py',['main','F-SHM'],10800)]:
 p,rc=run('E4-F-netbase-'+(args[0] if args else 'freeze'),['python3',str(ROOT/'scripts'/name)]+args,timeout=timeout)
 if rc:raise RuntimeError('F E4 stopped; preserve failed run '+p.name)
(ROOT/'analysis/remaining-execution-complete.json').write_text(json.dumps({'E3_and_E4_execution_finished':True,'final_analysis_audit_cleanup_bundle_pending':True},indent=2))
