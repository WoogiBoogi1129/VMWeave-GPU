"""Delete only recorded owned objects whose current UID and label match the ledger."""
import json,pathlib,subprocess,time
from record import ROOT
from prepare_vm import k,NS,LABEL
records=[json.loads(x) for x in (ROOT/'build/owned.jsonl').read_text().splitlines()];uids={}
for r in records:uids.setdefault((r['kind'],r['namespace'],r['name']),set()).add(r['uid'])
order=['ChannelAttachment','SharedMemoryChannel','GPURequest','VirtualMachine','Pod','PersistentVolumeClaim','PersistentVolume','GPUProfile'];report=[]
for kind in order:
 for (knd,ns,name),known in uids.items():
  if knd!=kind:continue
  args=['-n',ns] if ns else [];x=k('get',kind,name,*args,'--ignore-not-found','-o','json')
  if not isinstance(x,dict):report.append({'kind':kind,'name':name,'state':'already absent'});continue
  assert x['metadata']['uid'] in known,'UID changed outside owned ledger: '+name
  assert all(x['metadata'].get('labels',{}).get(key)==val for key,val in LABEL.items()),'Ownership label mismatch: '+name
  if kind=='VirtualMachine':assert x['spec']['runStrategy']=='Halted','Must halt VM and observe reclaim before cleanup'
  if kind=='SharedMemoryChannel':assert x.get('status',{}).get('phase')=='Stopped','Do not remove finalizers or bypass incomplete reclaim'
  response=k('delete',kind,name,*args,'--wait=true','--timeout=90s');report.append({'kind':kind,'name':name,'uid':x['metadata']['uid'],'state':'deleted','response':response})
(ROOT/'analysis/owned-object-cleanup.json').write_text(json.dumps(report,indent=2));print('Scoped cleanup complete:',len(report),'ledger entries examined')
