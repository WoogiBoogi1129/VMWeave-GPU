import json
from pathlib import Path
from profile_control import broker_mode,start_trace,stop_trace
from measure_stage import measure
from analyze_cell import analyze
from record import ROOT
c=json.loads((ROOT/'raw/qualification-P/A/identity.json').read_text())
for g in ['P0','P-bulk']:
 for d in ['H2D','D2H']:
  for mode in ['profile','baseline']:
   name=f'qualification-{g}-{d}-{mode}'
   broker_mode(c,mode=='profile');job=start_trace(c,g,name) if mode=='profile' else None
   try:measure(c,g,d,67108864,3,0,ROOT/'raw'/name,profile=mode=='profile')
   finally:
    if job:stop_trace(job)
   print(analyze(ROOT/'raw'/name),flush=True)
