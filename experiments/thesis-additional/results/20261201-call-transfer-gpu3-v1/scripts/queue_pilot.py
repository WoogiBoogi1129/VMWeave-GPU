import time,subprocess,json
from record import ROOT
while subprocess.run(['systemctl','--user','is-active','comm-20261201-qual-f2.service'],capture_output=True,text=True).stdout.strip() in ['active','activating']:time.sleep(5)
rows=[json.loads(p.read_text()) for p in (ROOT/'raw').glob('qualification2-*/result.json') if 'idle-B' not in str(p)]
assert len(rows)==44 and all(r['valid'] for r in rows),(len(rows),sum(r['valid'] for r in rows))
legacy=[json.loads(p.read_text()) for p in (ROOT/'raw').glob('legacy-qualification2-E4-*/result.json')]
assert len(legacy)==2 and all(r['valid'] for r in legacy)
from prepare_vm import k,NS
for vm in ['comm-1201-f-vm','comm-1201-f-b','comm-1201-q-a','comm-1201-q-b']:assert not isinstance(k('get','vmi',vm,'-n',NS,'--ignore-not-found','-o','json'),dict)
from campaign import launch
launch('pilot',3)
