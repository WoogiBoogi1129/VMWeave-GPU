import subprocess,time,json
from record import ROOT,run
while True:
 p=subprocess.run(['systemctl','--user','is-active','comm-20261201-qual-p.service'],capture_output=True,text=True)
 if p.stdout.strip() not in ['active','activating']:break
 time.sleep(5)
# Do not overlap with a failed partial startup. Require both P VMIs absent.
from prepare_vm import k,NS
for name in ['comm-1201-q-a','comm-1201-q-b']:
 assert not isinstance(k('get','vmi',name,'-n',NS,'--ignore-not-found','-o','json'),dict),'P VMI still active'
p,rc=run('qualification-F',['python3',str(ROOT/'scripts/qualification_f.py')],timeout=3600)
raise SystemExit(rc)
