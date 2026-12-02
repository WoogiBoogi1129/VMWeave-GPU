from pathlib import Path
from record import ROOT
from vm_lifecycle import start,halt
from measure_common import measure
import subprocess,json
out=ROOT/'raw/qualification2-P-pair';out.mkdir();a=b=None
try:
 a=start(out/'A','comm-1201-q-a');b=start(out/'B','comm-1201-q-b')
 print(subprocess.check_output(a['ssh']+['command -v strace || true; cat /etc/vmweave/guest-broker.env'],text=True),flush=True)
 for group in ['P0','P-batch','P-bulk']:
  cases=[('A',0,100)] if group=='P0' else []
  if group!='P-bulk':cases += [('B',k,3) for k in [1,10,100,1000]]
  if group!='P-batch':cases += [(d,s,3) for s in [4096,65536,1048576,16777216,67108864] for d in ['H2D','D2H']]
  for kind,size,n in cases:
   x=measure(a,group,kind,size,n,0,ROOT/'raw'/f'qualification2-{group}-{kind}-{size}',trace=(kind in ['A','H2D','D2H'] or (kind=='B' and ((group=='P0' and size==10) or (group=='P-batch' and size==1000)))))
   if not x['valid']:print('QUALIFICATION_FAILURE',group,kind,size,flush=True)
finally:
 if a:halt(out/'stop-A','comm-1201-q-a')
 if b:halt(out/'stop-B','comm-1201-q-b')
