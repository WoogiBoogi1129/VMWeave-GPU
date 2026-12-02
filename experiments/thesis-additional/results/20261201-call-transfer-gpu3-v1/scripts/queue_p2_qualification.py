import subprocess,time
from record import ROOT,run
while True:
 p=subprocess.run(['systemctl','--user','is-active','comm-20261201-qual-f.service'],capture_output=True,text=True)
 if p.stdout.strip() not in ['active','activating']:break
 time.sleep(5)
from prepare_vm import k,NS
for name in ['comm-1201-f-vm','comm-1201-f-b']:assert not isinstance(k('get','vmi',name,'-n',NS,'--ignore-not-found','-o','json'),dict)
p,rc=run('qualification-P-v2',['python3',str(ROOT/'scripts/qualification_p_v2.py')],timeout=3600)
raise SystemExit(rc)
