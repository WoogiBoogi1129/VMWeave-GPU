"""Restore exact owned disk bytes before allowing queued E3 to start."""
import pathlib,json,hashlib,subprocess,os,signal,datetime,sys
from record import ROOT
from prepare_vm import k,NS,LABEL
p=ROOT/'analysis/idle-quota-disk-stash.json';r=json.loads(p.read_text());assert r['sequencer_paused'] and not r['restored'];assert (ROOT/'analysis/main-phase1-execution-complete.json').exists(),'Main must finish and its obsolete owned disk may be retired first'
def digest(f):
 h=hashlib.sha256()
 with f.open('rb') as stream:
  for b in iter(lambda:stream.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
for row in r['disks']:
 vm=k('get','vm',row['vm'],'-n',NS,'-o','json');assert vm['metadata']['uid']==row['vm_uid'] and vm['spec']['runStrategy']=='Halted';assert all(vm['metadata']['labels'].get(a)==b for a,b in LABEL.items())
 source=pathlib.Path(row['source']);backup=pathlib.Path(row['backup']);assert not source.exists() and backup.is_file();assert digest(backup)==row['sha256']
 assert os.statvfs(source.parent).f_bavail*os.statvfs(source.parent).f_frsize > row['source_allocated_bytes']+2*2**30
 subprocess.run(['cp','--reflink=never','--sparse=always',str(backup),str(source)],check=True);source.chmod(row['mode']);assert digest(source)==row['sha256'];row['restored_verified']=True;p.write_text(json.dumps(r,indent=2));backup.unlink();print('RESTORED_VERIFIED',row['vm'],flush=True)
r['restored']=True;r['restored_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();p.write_text(json.dumps(r,indent=2));pathlib.Path(r['disks'][0]['backup']).parent.rmdir()
# A separately supervised recovery can perform the restore sequentially after
# the original sequencer disappeared; never send a signal to its recycled PID.
if '--restore-only' in sys.argv:
 r['sequencer_resumed']=False;r['restored_by_sequential_recovery']=True;p.write_text(json.dumps(r,indent=2));print('RESTORE COMPLETE; RECOVERY SUPERVISOR CONTROLS E3',flush=True)
else:
 assert 'scripts/run_phase1_then_e3.py' in pathlib.Path('/proc',str(r['sequencer_pid']),'cmdline').read_bytes().decode().replace('\0',' ')
 os.kill(r['sequencer_pid'],signal.SIGCONT);r['sequencer_resumed']=True;p.write_text(json.dumps(r,indent=2));print('E3 SEQUENCER RESUMED',flush=True)
