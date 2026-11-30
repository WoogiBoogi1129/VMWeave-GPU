import json
from record import ROOT,run
from vm_lifecycle import start,halt
from active_lifecycle import active_stop
import extended_nw
c=start(ROOT/'raw/qualification-active-generation')
assert extended_nw.measure('P0',c)['valid']
r=active_stop(c,0,'qualification')
c2=start(ROOT/'raw/qualification-active-followup-generation')
try:
 p,rc=run('qualification-active-followup-smoke',c2['ssh']+['sudo env VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_KERNEL_BATCH=0 LD_LIBRARY_PATH=/opt/vmweave/lib /opt/vmweave/bin/guest-gpu-smoke 37 2'],timeout=40)
 result={'reclaim':r,'followup_passed':rc==0,'followup_run':p.name,'followup_identity':c2};(ROOT/'analysis/active-stop-qualification.json').write_text(json.dumps(result,indent=2));assert rc==0
finally:halt(ROOT/'raw/qualification-active-followup-stop')
