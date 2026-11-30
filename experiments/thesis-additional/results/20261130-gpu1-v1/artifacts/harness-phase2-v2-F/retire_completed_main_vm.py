"""Release only the completed phase1 VM and its owned disks after full cell review."""
import json,pathlib,subprocess,datetime
from record import ROOT
from prepare_vm import k,NS,LABEL
assert (ROOT/'analysis/main-phase1-execution-complete.json').exists()
for pattern,count in [('main-E1-*/result.json',120),('main-E5b-*/result.json',80),('main-E2-*/result.json',30)]:
 files=list((ROOT/'raw').glob(pattern));assert len(files)==count,(pattern,len(files));assert all(json.loads(f.read_text()).get('valid') for f in files), 'Review failed cells before retirement'
assert json.loads((ROOT/'raw/main-followup-b10.json').read_text())['passed']
assert not subprocess.check_output(['nvidia-smi','-i','3','--query-compute-apps=pid','--format=csv,noheader'],text=True).strip()
ledger=[json.loads(x) for x in (ROOT/'build/owned.jsonl').read_text().splitlines()];report=[]
def remove(kind,name,namespace):
 args=['-n',namespace] if namespace else [];x=k('get',kind,name,*args,'--ignore-not-found','-o','json')
 if not isinstance(x,dict):report.append({'kind':kind,'name':name,'already_absent':True});return
 assert any(a['kind']==kind and a['name']==name and a['namespace']==namespace and a['uid']==x['metadata']['uid'] for a in ledger),'Unverified UID'
 assert all(x['metadata'].get('labels',{}).get(a)==b for a,b in LABEL.items())
 if kind=='SharedMemoryChannel':assert x['status']['phase']=='Stopped'
 if kind=='VirtualMachine':assert x['spec']['runStrategy']=='Halted' and x['status']['printableStatus']=='Stopped'
 k('delete',kind,name,*args,'--wait=true','--timeout=90s');report.append({'kind':kind,'name':name,'uid':x['metadata']['uid'],'deleted':True})
for kind in ['SharedMemoryChannel','GPURequest','VirtualMachine']:remove(kind,'thesis-1130-p-a',NS)
for kind,namespace in [('PersistentVolumeClaim',NS),('PersistentVolume',None)]:
 for suffix in ['root','shm']:remove(kind,'thesis-1130-p-a-'+suffix,namespace)
source=pathlib.Path('/tmp/vmweave-thesis-20261130/root/disk.img');assert source.is_file() and not source.is_symlink();size=source.stat().st_blocks*512;source.unlink()
(ROOT/'analysis/main-vm-retirement.json').write_text(json.dumps({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'review':'120 E1,80 E5b,30 E2 group results valid; final followup GPU smoke passed; main execution marker present','objects':report,'owned_disk_unlinked':str(source),'allocated_bytes_released':size,'base_qcow2_preserved_for_E4':True},indent=2));print('Completed main VM retired; disk bytes released',size)
