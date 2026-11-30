"""Sequential exclusive-GPU phases; no background overlap and no silent retries."""
from record import ROOT,run
for name,timeout in [('main_campaign.py',18000),('e3_campaign.py',10800)]:
 p,rc=run('main-'+name[:-3],['python3',str(ROOT/'scripts'/name)],timeout=timeout)
 if rc:raise RuntimeError('Phase stopped; inspect retained run '+p.name)
