"""Reconcile reused Pod IPs only against previously verified persistent VM keys."""
import pathlib,json,subprocess,time,threading
from record import ROOT
from prepare_vm import PRIVATE,NS,LABEL
class Watch:
 def __init__(self,out):
  self.out=pathlib.Path(out);self.out.mkdir();self.stop=threading.Event();self.error=None;self.seen=set();self.expected=json.loads((PRIVATE/'flyt-verified-hostkeys.json').read_text());self.thread=threading.Thread(target=self.loop);self.thread.start()
 def loop(self):
  try:
   while not self.stop.is_set():
    data=json.loads(subprocess.check_output(['kubectl','get','vmi','-n',NS,'-o','json'],text=True,timeout=15))
    for v in data['items']:
     name=v['metadata']['name'];uid=v['metadata']['uid']
     if name not in self.expected or uid in self.seen or v.get('status',{}).get('phase')!='Running':continue
     vm=json.loads(subprocess.check_output(['kubectl','get','vm',name,'-n',NS,'-o','json'],text=True,timeout=15));assert all(vm['metadata'].get('labels',{}).get(k)==value for k,value in LABEL.items())
     ledger=[json.loads(s) for s in (ROOT/'build/owned.jsonl').read_text().splitlines()];assert any(x['kind']=='VirtualMachine' and x['name']==name and x['uid']==vm['metadata']['uid'] for x in ledger)
     interfaces=v['status'].get('interfaces',[])
     if not interfaces or not interfaces[0].get('ipAddress'):continue
     ip=interfaces[0]['ipAddress'];scan=subprocess.run(['ssh-keyscan','-T','2','-t','ed25519',ip],capture_output=True,text=True,timeout=5)
     keys={tuple(s.split()[1:3]) for s in scan.stdout.splitlines() if s and not s.startswith('#')};expected=self.expected[name];key=(expected['key_type'],expected['key'])
     if not keys:continue
     assert key in keys,'Persistent VM host key differs from verified key: '+name
     kh=PRIVATE/'flyt-known-hosts';old=subprocess.run(['ssh-keygen','-F',ip,'-f',str(kh)],capture_output=True,text=True).stdout;oldkeys={tuple(s.split()[1:3]) for s in old.splitlines() if s and not s.startswith('#')}
     changed=oldkeys!={key}
     if changed:
      subprocess.run(['ssh-keygen','-R',ip,'-f',str(kh)],capture_output=True,check=True)
      with kh.open('a') as f:f.write(ip+' '+key[0]+' '+key[1]+'\n')
     (self.out/(uid+'.json')).write_text(json.dumps({'vm':name,'vmi_uid':uid,'ip':ip,'verified_against_persistent_vm_key':True,'dedicated_known_hosts_updated':changed,'host_monotonic_ns':time.monotonic_ns()},indent=2));self.seen.add(uid)
    self.stop.wait(5)
  except Exception as exc:
   self.error=repr(exc);(self.out/'watch-failure.json').write_text(json.dumps({'error':self.error}))
 def close(self):
  self.stop.set();self.thread.join(timeout=30)
  if self.error:raise RuntimeError(self.error)
