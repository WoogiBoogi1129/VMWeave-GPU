from pathlib import Path
import subprocess,json,hashlib
from record import ROOT
import vm_lifecycle as p
from prepare_vm import k,NS
for name in ['comm-1201-q-a','comm-1201-q-b','comm-1201-f-vm','comm-1201-f-b']:assert not isinstance(k('get','vmi',name,'-n',NS,'--ignore-not-found','-o','json'),dict),'Existing campaign VM still running'
out=ROOT/'raw/profile-guest-preparation';out.mkdir()
try:
 c=p.start(out/'A','comm-1201-q-a')
 observed=subprocess.check_output(c['ssh']+['sha256sum /opt/vmweave/control/guest_broker.py'],text=True).split()[0]
 assert observed==hashlib.sha256((ROOT/'build/guest_broker.original.py').read_bytes()).hexdigest()
 subprocess.run(c['scp']+[str(ROOT/'build/guest_broker.profile.py'),'ubuntu@'+c['ip']+':/tmp/guest_broker.profile.py'],check=True)
 subprocess.run(c['ssh']+['sudo cp /tmp/guest_broker.profile.py /opt/vmweave/control/guest_broker.py && sudo rm -f /tmp/vmw-stage-enabled'],check=True)
finally:p.halt(out/'stop-A','comm-1201-q-a')
