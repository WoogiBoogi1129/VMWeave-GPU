import json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from record import ROOT
import vm_lifecycle as p
import flyt_pair_lifecycle as f
from profile_control import start_trace,stop_trace
from measure_common import measure as prime
from measure_stage import measure
from analyze_cell import analyze
out=ROOT/'raw/qualification-P'
with ThreadPoolExecutor(max_workers=2) as pool:
 jobs=[pool.submit(p.halt,out/('stop-'+s),'comm-1201-q-'+i) for i,s in [('a','A'),('b','B')]]
 for j in jobs:j.result()
out=ROOT/'raw/qualification-F';out.mkdir()
try:
 with ThreadPoolExecutor(max_workers=2) as pool:
  fa=pool.submit(f.start,'a',out/'A');fb=pool.submit(f.start,'b',out/'B');a=fa.result();b=fb.result()
 assert prime(b,'F-SHM','A',0,10,0,out/'idle-B-prime')['valid']
 assert prime(a,'F-SHM','A',0,10,0,out/'A-prime')['valid']
 for d in ['H2D','D2H']:
  for mode in ['baseline','profile']:
   name=f'qualification-F-SHM-{d}-{mode}';job=start_trace(a,'F-SHM',name,a['backend_uid']) if mode=='profile' else None
   try:measure(a,'F-SHM',d,67108864,3,0,ROOT/'raw'/name,profile=mode=='profile')
   finally:
    if job:stop_trace(job)
   print(analyze(ROOT/'raw'/name),flush=True)
finally:
 with ThreadPoolExecutor(max_workers=2) as pool:
  jobs=[pool.submit(f.stop,i,out/('stop-'+s)) for i,s in [('a','A'),('b','B')]]
  for j in jobs:j.result()
