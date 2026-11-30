"""Free owned disk capacity only between timed groups; guard E3 until restore."""
import pathlib,json,os,signal,time,subprocess,hashlib,stat,datetime
from record import ROOT
from prepare_vm import k,NS,LABEL
main_pid=2736713;sequencer_pid=2736712;gate=ROOT/'raw/main-generation-b01-P0';dest=pathlib.Path('/dev/shm/vmweave-thesis-20261130-disk-stash');manifest=ROOT/'analysis/idle-quota-disk-stash.json'
def check(pid,needle):assert needle in pathlib.Path('/proc',str(pid),'cmdline').read_bytes().decode().replace('\0',' ')
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
check(main_pid,'scripts/main_campaign.py');check(sequencer_pid,'scripts/run_phase1_then_e3.py')
while not gate.exists():
 check(main_pid,'scripts/main_campaign.py');time.sleep(.2)
os.kill(main_pid,signal.SIGSTOP);paused_main=True
record={'started_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'main_pid':main_pid,'sequencer_pid':sequencer_pid,'gate':str(gate),'disks':[],'main_paused_outside_measurement':True,'sequencer_paused':False,'restored':False}
try:
 assert not list((ROOT/'raw').glob('main-E1-b01-P0-*')),'Too late: no disk action permitted during measurement'
 check(sequencer_pid,'scripts/run_phase1_then_e3.py');os.kill(sequencer_pid,signal.SIGSTOP);record['sequencer_paused']=True
 dest.mkdir(mode=0o700);assert os.statvfs(dest).f_bavail*os.statvfs(dest).f_frsize>40*2**30
 manifest.write_text(json.dumps(record,indent=2));print('PAUSED_BEFORE_P1_MEASUREMENT; E3 SEQUENCER GUARDED',flush=True)
 for name in ['thesis-1130-q-a','thesis-1130-q-b']:
  vm=k('get','vm',name,'-n',NS,'-o','json');assert vm['spec']['runStrategy']=='Halted' and vm['status']['printableStatus']=='Stopped';assert all(vm['metadata']['labels'].get(a)==b for a,b in LABEL.items());assert not isinstance(k('get','vmi',name,'-n',NS,'--ignore-not-found','-o','json'),dict)
  source=pathlib.Path('/tmp/vmweave-thesis-20261130')/(name+'-root')/'disk.img';backup=dest/(name+'.img');assert source.is_file() and not source.is_symlink();info=source.stat();assert info.st_size==16*2**30
  subprocess.run(['cp','--reflink=never','--sparse=always',str(source),str(backup)],check=True);backup.chmod(0o600)
  a=digest(source);b=digest(backup);assert a==b
  row={'vm':name,'vm_uid':vm['metadata']['uid'],'source':str(source),'backup':str(backup),'sha256':a,'bytes':info.st_size,'source_allocated_bytes':info.st_blocks*512,'backup_allocated_bytes':backup.stat().st_blocks*512,'mode':stat.S_IMODE(info.st_mode),'verified':True,'source_removed':False};record['disks'].append(row);manifest.write_text(json.dumps(record,indent=2))
  source.unlink();row['source_removed']=True;manifest.write_text(json.dumps(record,indent=2));print('STASH_VERIFIED',name,row['source_allocated_bytes'],flush=True)
 record['complete']=True
finally:
 record['ended_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();manifest.write_text(json.dumps(record,indent=2));check(main_pid,'scripts/main_campaign.py');os.kill(main_pid,signal.SIGCONT);record['main_resumed']=True;manifest.write_text(json.dumps(record,indent=2));print('MAIN_RESUMED; KEEP SEQUENCER STOPPED UNTIL DISKS RESTORED',flush=True)
