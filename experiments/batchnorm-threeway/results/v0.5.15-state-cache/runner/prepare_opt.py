from pathlib import Path
from record import ROOT
import vm_lifecycle as vm
import hashlib,subprocess as sp
name='bn-threeway-p'
c=vm.start(ROOT/'raw/setup-start',name)
def sh(s): return sp.check_output(c['ssh']+[s],text=True)
original=ROOT/'build/guest0514/guest_broker.py'
current='/opt/vmweave/control/guest_broker.py'
try:
    assert sh('sha256sum '+current).split()[0]==hashlib.sha256(original.read_bytes()).hexdigest()
    settings=sh('cat /etc/vmweave/guest-broker.env')
    (ROOT/'build/original-broker.env').write_text(settings)
    assert all(v in settings.splitlines() for v in ['VMWEAVE_BULK_COPY=0','VMWEAVE_KERNEL_BATCH=0'])
    for key in ['VMWEAVE_BULK_COPY','VMWEAVE_KERNEL_BATCH']:
        settings=settings.replace(key+'=0',key+'=1')
    sp.run(c['ssh']+['sudo tee /etc/vmweave/guest-broker.env >/dev/null'],input=settings,text=True,check=True)
    with (ROOT/'build/broker-diagnostic.py').open('rb') as f:
        sp.run(c['ssh']+['sudo tee '+current+'.bn-next >/dev/null && sudo chmod --reference='+current+' '+current+'.bn-next && sudo mv '+current+'.bn-next '+current],stdin=f,check=True)
    print(sh('sudo sync; sha256sum '+current),flush=True)
finally:
    vm.halt(ROOT/'raw/setup-stop',name)
