"""Sequential E3 recovery and qualification-gated E4; preserve failed attempts."""
import pathlib,json,datetime
from record import ROOT,run
from vm_lifecycle import halt
from quota_hostkey_watch import Watch
out=ROOT/'raw'/('e3-readiness-recovery-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));out.mkdir()
partial=ROOT/'raw/main-E3-single-b00-1024';assert not (partial/'result.json').exists() and not (partial/'allocation').exists()
partial.rename(out/'original-preparation-attempt')
halt(out/'halt-incomplete-preparation','thesis-1130-q-a')
watch=Watch(out/'verified-hostkey-reconciliation')
steps=[('e3_campaign.py',[],10800),('reconfigure_quota_vm.py',['thesis-1130-q-a','8192'],300),('reconfigure_quota_vm.py',['thesis-1130-q-b','8192'],300),('prepare_flyt_pair_vm.py',[],600),('e4_campaign.py',['qualification','P0','F-SHM'],3600),('freeze_e4.py',['P0','F-SHM'],120),('e4_campaign.py',['main','P0','F-SHM'],10800)]
try:
 for name,args,timeout in steps:
  p,rc=run('remaining-'+name[:-3]+('-'+args[0] if args else ''),['python3',str(ROOT/'scripts'/name)]+args,timeout=timeout)
  if rc:raise RuntimeError('Stopped without silent retry: '+p.name)
finally:watch.close()
(ROOT/'analysis/remaining-execution-complete.json').write_text(json.dumps({'E3_and_E4_execution_finished':True,'final_analysis_audit_cleanup_bundle_pending':True},indent=2))
