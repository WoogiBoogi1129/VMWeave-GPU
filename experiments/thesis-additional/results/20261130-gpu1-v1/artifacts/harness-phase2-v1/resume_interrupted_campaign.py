"""Resume unchanged measurement harness under a user systemd service."""
import json,pathlib,datetime,hashlib
from record import ROOT,run
from prepare_vm import k,NS,LABEL
import flyt_lifecycle

stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
out=ROOT/'raw'/('interruption-recovery-'+stamp);out.mkdir()
ledger=[json.loads(line) for line in (ROOT/'build/owned.jsonl').read_text().splitlines()]
objects=[]
for kind,name in [('VirtualMachine','thesis-1130-f-vm'),('Pod','thesis-1130-f-backend')]:
 x=k('get',kind,name,'-n',NS,'-o','json')
 assert all(x['metadata'].get('labels',{}).get(a)==b for a,b in LABEL.items())
 assert any(row['kind']==kind and row['name']==name and row['namespace']==NS and row['uid']==x['metadata']['uid'] for row in ledger)
 objects.append(x)
(out/'interrupted-owned-resources.json').write_text(json.dumps(objects,indent=2))
partial=ROOT/'raw/main-generation-b06-F-SHM'
assert partial.is_dir() and not list(partial.iterdir()),'Nonempty partial data requires explicit review'
assert not list((ROOT/'raw').glob('main-E*-b06-F-SHM*')),'A measured partial group must not be overwritten'
partial.rename(out/'original-empty-generation-directory')
flyt_lifecycle.stop(out/'stop-interrupted-F-preparation')
recovery={'detected_utc':stamp,'last_progress_utc':'2026-11-30T07:20:45.745322+00:00','original_main_run':'raw/20261130T051827Z-main-main_campaign-729f57','interruption_reason':'Original execution and storage guardian processes absent; no recorded exit status or traceback. Exact cause and termination time unproven.','interrupted_phase':'block6 F-SHM preparation; no measured cell started','preserved_completed_groups':19,'recovery_evidence':str(out.relative_to(ROOT)),'protocol_sha256':hashlib.sha256((ROOT/'protocol.json').read_bytes()).hexdigest(),'measurement_scripts_unchanged':True,'supervision':'user systemd service; no global cluster or driver changes'}
(ROOT/'analysis/interruption-recovery.json').write_text(json.dumps(recovery,indent=2))
for name,args,timeout in [('main_campaign.py',[],18000),('retire_completed_main_vm.py',[],900),('restore_idle_quota_disks.py',['--restore-only'],900),('e3_campaign.py',[],10800)]:
 p,rc=run('recovery-'+name[:-3],['python3',str(ROOT/'scripts'/name)]+args,timeout=timeout)
 if rc:raise RuntimeError('Recovery stopped; retained run '+p.name)
 if name=='restore_idle_quota_disks.py':
  (ROOT/'analysis/storage-transition-complete.json').write_text(json.dumps({'restored_and_E3_released':True,'manifest':'analysis/idle-quota-disk-stash.json','sequencing':'recovery supervisor, no signal to original PID'},indent=2))
print('RECOVERED_PHASE1_AND_E3_COMPLETE',flush=True)
