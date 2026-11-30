"""Wait without GPU use; restore stashed E3 disks before releasing phase sequencer."""
import time,json
from record import ROOT,run
while not (ROOT/'analysis/main-phase1-execution-complete.json').exists():time.sleep(10)
for name in ['retire_completed_main_vm.py','restore_idle_quota_disks.py']:
 p,rc=run('storage-transition-'+name[:-3],['python3',str(ROOT/'scripts'/name)],timeout=900)
 if rc:raise RuntimeError('Storage transition needs review; E3 sequencer remains stopped: '+p.name)
(ROOT/'analysis/storage-transition-complete.json').write_text(json.dumps({'restored_and_E3_released':True,'manifest':'analysis/idle-quota-disk-stash.json'},indent=2));print('STORAGE_TRANSITION_COMPLETE',flush=True)
