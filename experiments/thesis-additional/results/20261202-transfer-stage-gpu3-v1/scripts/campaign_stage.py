"""64MiB-only diagnostic paired blocks; reuse owned VMs, fresh backend generations."""
from pathlib import Path
import json,time,subprocess,datetime,traceback
from concurrent.futures import ThreadPoolExecutor
from record import ROOT
import vm_lifecycle as p
import flyt_pair_lifecycle as f
from profile_control import broker_mode,start_trace,stop_trace
from measure_stage import measure
from measure_common import measure as prime
from analyze_cell import analyze
from capture_generation import capture
def status(**d):
 d['updated_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();(ROOT/'STATUS.json').write_text(json.dumps(d,indent=2))
def cell(c,group,direction,n,mode,name,pod_uid=None):
 enabled=mode=='profile'
 config=broker_mode(c,enabled) if group!='F-SHM' else {'enabled':enabled,'broker':'not applicable; F-SHM has no VMWeave Broker'}
 trace=start_trace(c,group,name,pod_uid) if enabled else None
 try:
  result=measure(c,group,direction,67108864,n,2,ROOT/'raw'/name,profile=enabled)
  (ROOT/'raw'/name/'mode-config.json').write_text(json.dumps(config,indent=2));assert result['valid']
 finally:
  if trace:stop_trace(trace)
 return analyze(ROOT/'raw'/name)
def launch(stage,blocks):
 for block in range(blocks):
  families=['F','P'] if block%2==0 else ['P','F']
  for family in families:
   out=ROOT/'raw'/f'{stage}-b{block:02d}-session-{family}';out.mkdir();isf=family=='F';a=b=None
   try:
    status(stage=stage,block=block+1,blocks=blocks,family=family,state='starting_pair')
    with ThreadPoolExecutor(max_workers=2) as pool:
     fa=pool.submit(f.start,'a',out/'A') if isf else pool.submit(p.start,out/'A','comm-1201-q-a')
     fb=pool.submit(f.start,'b',out/'B') if isf else pool.submit(p.start,out/'B','comm-1201-q-b')
     a=fa.result();b=fb.result()
    if isf:
     assert prime(b,'F-SHM','A',0,10,0,out/'idle-B-prime')['valid']
     assert prime(a,'F-SHM','A',0,10,0,out/'A-backend-prime')['valid']
    groups=['F-SHM'] if isf else ['P0','P-bulk'] if block%2==0 else ['P-bulk','P0']
    for gi,group in enumerate(groups):
     directions=['H2D','D2H'] if block%2==0 else ['D2H','H2D']
     for di,d in enumerate(directions):
      order_index=block+['F-SHM','P0','P-bulk'].index(group)+['H2D','D2H'].index(d)
      modes=['baseline','profile'] if order_index%2==0 else ['profile','baseline']
      for mode in modes:
       name=f'{stage}-b{block:02d}-{group}-{d}-{mode}'
       status(stage=stage,block=block+1,blocks=blocks,group=group,direction=d,mode=mode,state='measuring')
       summary=cell(a,group,d,8 if stage=='pilot' else 16,mode,name,a['backend_uid'] if isf else None)
       print(json.dumps({'cell':name,'valid':True,'summary':summary}),flush=True)
    capture(a,out/'capture-A','F-SHM' if isf else 'P0')
    capture(b,out/'capture-B','F-SHM' if isf else 'P0',pod='comm-1201-f-b-backend' if isf else None)
   except Exception as e:
    (out/'failure.json').write_text(json.dumps({'error':str(e),'traceback':traceback.format_exc()},indent=2));raise
   finally:
    with ThreadPoolExecutor(max_workers=2) as pool:
     futures=[pool.submit(f.stop,i,out/('stop-'+s)) if isf else pool.submit(p.halt,out/('stop-'+s),'comm-1201-q-'+i) for i,s in [('a','A'),('b','B')]]
     for future in futures:future.result()
  status(stage=stage,block=block+1,blocks=blocks,state='block_complete')
 status(stage=stage,blocks=blocks,state='measurements_complete')
if __name__=='__main__':
 import sys
 launch(sys.argv[1],int(sys.argv[2]))
