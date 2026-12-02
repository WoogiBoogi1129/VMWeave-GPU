from pathlib import Path
from record import ROOT
import flyt_pair_lifecycle as flyt
from measure_common import measure
from interference_runner import trial
import subprocess,json
out=ROOT/'raw/qualification2-F-pair';out.mkdir();a=b=None
try:
 a=flyt.start('a',out/'A');b=flyt.start('b',out/'B')
 measure(b,'F-SHM','A',0,10,0,ROOT/'raw/qualification2-F-idle-B-prime')
 print(subprocess.check_output(a['ssh']+['command -v strace || true'],text=True),flush=True)
 cases=[('A',0,100)]+[('B',k,3) for k in [1,10,100,1000]]+[(d,s,3) for s in [4096,65536,1048576,16777216,67108864] for d in ['H2D','D2H']]
 for kind,size,n in cases:
  x=measure(a,'F-SHM',kind,size,n,0,ROOT/'raw'/f'qualification2-F-SHM-{kind}-{size}',trace=(kind=='A' or (kind in ['H2D','D2H'] and size==67108864)))
  if not x['valid']:print('QUALIFICATION_FAILURE','F-SHM',kind,size,flush=True)
 for kind in ['H2D','D2H']:trial('F-SHM',0,kind,'A',a,b,'legacy-qualification2',duration=5)
finally:
 flyt.stop('a',out/'stop-A');flyt.stop('b',out/'stop-B')
