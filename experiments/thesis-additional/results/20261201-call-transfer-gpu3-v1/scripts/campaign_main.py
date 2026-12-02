"""Paired blocks; exclusive sequential GPU groups; persistent systemd runner."""
import json,time,subprocess,traceback,datetime,hashlib,sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from record import ROOT
import vm_lifecycle as p
import flyt_pair_lifecycle as f
from measure_common import measure
from interference_runner import trial
from capture_generation import capture
SIZES=[4096,65536,1048576,16777216,67108864]
KS=[1,10,100,1000]
PILOT_ORDERS=[['F-SHM','P0','X'],['P0','X','F-SHM'],['X','F-SHM','P0']]
MAIN_ORDERS=[['F-SHM','P0','X'],['X','P0','F-SHM'],['P0','X','F-SHM'],['F-SHM','X','P0'],['X','F-SHM','P0'],['P0','F-SHM','X'],['F-SHM','P0','X'],['X','P0','F-SHM'],['P0','X','F-SHM'],['F-SHM','X','P0']]
def status(**kw):
 kw.update(updated_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());(ROOT/'STATUS.json').write_text(json.dumps(kw,indent=2))
def cases(group,block):
 a=[('A',0)] if group in ['F-SHM','P0'] else []
 if group!='P-bulk':a += [('B',k) for k in KS]
 if group!='P-batch':a += [(d,s) for s in SIZES for d in (['H2D','D2H'] if block%2==0 else ['D2H','H2D'])]
 return a
def count(kind,size,stage):
 if stage=='pilot':return 100 if kind=='A' else 5 if kind=='B' else 8
 spec=json.loads((ROOT/'protocol.json').read_text());return spec['iterations'][kind][str(size)]
def launch(stage,blocks):
 orders=PILOT_ORDERS if stage=='pilot' else MAIN_ORDERS
 for block in range(blocks):
  for session,group in enumerate(orders[block]):
   out=ROOT/'raw'/f'{stage}-b{block:02d}-session{session}-{group}';out.mkdir()
   a=b=None;isf=group=='F-SHM'
   try:
    status(stage=stage,block=block+1,blocks=blocks,group=group,state='starting_pair')
    if isf:
     with ThreadPoolExecutor(max_workers=2) as pool:
      fa=pool.submit(f.start,'a',out/'A');fb=pool.submit(f.start,'b',out/'B');a=fa.result();b=fb.result()
     prime=measure(b,'F-SHM','A',0,10,0,out/'idle-B-prime');assert prime['valid']
    else:
     with ThreadPoolExecutor(max_workers=2) as pool:
      fa=pool.submit(p.start,out/'A','comm-1201-q-a');fb=pool.submit(p.start,out/'B','comm-1201-q-b');a=fa.result();b=fb.result()
    for actual in (['P-batch','P-bulk'] if group=='X' and block%2==0 else ['P-bulk','P-batch'] if group=='X' else [group]):
     for kind,size in cases(actual,block):
      cell=ROOT/'raw'/f'{stage}-b{block:02d}-{actual}-{kind}-{size}'
      status(stage=stage,block=block+1,blocks=blocks,group=actual,kind=kind,size_or_K=size,state='measuring')
      try:measure(a,actual,kind,size,count(kind,size,stage),2,cell)
      except Exception as e:
       cell.mkdir(exist_ok=True);(cell/'failure.json').write_text(json.dumps({'status':'preparation_failure','error':str(e),'traceback':traceback.format_exc()},indent=2))
     if actual in ['P0','F-SHM']:
      for kind in ['H2D','D2H']:
       try:trial(actual,block,kind,'A',a,b,stage+'-legacy',duration=5 if stage=='pilot' else 10)
       except Exception as e:
        (out/('legacy-'+kind+'-failure.json')).write_text(json.dumps({'error':str(e),'traceback':traceback.format_exc()},indent=2))
    capture(a,out/'capture-A','F-SHM' if isf else 'P0')
    if isf:capture(b,out/'capture-B','F-SHM',pod='comm-1201-f-b-backend')
    else:capture(b,out/'capture-B','P0')
   except Exception as e:
    (out/'failure.json').write_text(json.dumps({'status':'preparation_failure','error':str(e),'traceback':traceback.format_exc()},indent=2))
    raise
   finally:
    if isf:
     with ThreadPoolExecutor(max_workers=2) as pool:
      futures=[pool.submit(f.stop,i,out/('stop-'+side)) for i,side in [('a','A'),('b','B')]]
      for future in futures:future.result()
    else:
     with ThreadPoolExecutor(max_workers=2) as pool:
      futures=[pool.submit(p.halt,out/('stop-'+side),'comm-1201-q-'+i) for i,side in [('a','A'),('b','B')]]
      for future in futures:future.result()
  status(stage=stage,block=block+1,blocks=blocks,state='block_complete')
 status(stage=stage,state='measurement_complete',blocks=blocks)
if __name__=='__main__':launch(sys.argv[1],int(sys.argv[2]))
