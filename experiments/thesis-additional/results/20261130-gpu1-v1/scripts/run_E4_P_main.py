"""Complete qualified independent P0 E4 while F-SHM diagnosis remains pending."""
import datetime,json
from record import ROOT,run
from quota_hostkey_watch import Watch
p,rc=run('freeze-E4-P0-scope',['python3',str(ROOT/'scripts/freeze_e4.py'),'P0'],timeout=120);assert rc==0
out=ROOT/'raw'/('E4-P0-main-supervision-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'));out.mkdir();watch=Watch(out/'verified-hostkey-reconciliation')
try:
 p,rc=run('E4-P0-main',['python3',str(ROOT/'scripts/e4_campaign.py'),'main','P0'],timeout=10800)
 if rc:raise RuntimeError('Preserved failed run '+p.name)
finally:watch.close()
(ROOT/'analysis/E4-P0-execution-complete.json').write_text(json.dumps({'main_P0_cells':45,'F_SHM_main_pending':True,'final_analysis_cleanup_bundle_pending':True},indent=2))
