"""Corrected B: same measured sequence arguments and output in every group."""
import json,subprocess,traceback,datetime,time,hashlib
from concurrent.futures import ThreadPoolExecutor
from record import ROOT
import vm_lifecycle as p
import flyt_pair_lifecycle as f
from measure_b import measure
from measure_common import measure as prime
from capture_generation import capture
KS=[1,10,100,1000]
def status(**d):
 d['updated_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();(ROOT/'STATUS.json').write_text(json.dumps(d,indent=2))
def launch(stage,blocks):
 for block in range(blocks):
  order=['F','P'] if block%2==0 else ['P','F']
  for session,family in enumerate(order):
   out=ROOT/'raw'/f'{stage}-b{block:02d}-session{session}-{family}';out.mkdir();isf=family=='F';a=b=None
   try:
    status(stage=stage,block=block+1,blocks=blocks,family=family,state='starting_pair',note='A/C original campaign complete; B corrected for matched measured arguments/output')
    with ThreadPoolExecutor(max_workers=2) as pool:
     if isf:fa=pool.submit(f.start,'a',out/'A');fb=pool.submit(f.start,'b',out/'B')
     else:fa=pool.submit(p.start,out/'A','comm-1201-q-a');fb=pool.submit(p.start,out/'B','comm-1201-q-b')
     a=fa.result();b=fb.result()
    if isf:assert prime(b,'F-SHM','A',0,10,0,out/'idle-B-prime')['valid']
    folder='/tmp/flyt-test' if isf else '/tmp/thesis-guest'
    subprocess.run(a['scp']+[str(ROOT/'build/guest/comm-b-probe'),'ubuntu@'+a['ip']+':'+folder+'/'],check=True)
    observed=subprocess.check_output(a['ssh']+['sha256sum '+folder+'/comm-b-probe'],text=True);assert observed.split()[0]==hashlib.sha256((ROOT/'build/guest/comm-b-probe').read_bytes()).hexdigest();(out/'B-probe-sha256.txt').write_text(observed)
    groups=['F-SHM'] if isf else ['P0','P-batch'] if block%2==0 else ['P-batch','P0']
    for group in groups:
     for k in KS:
      status(stage=stage,block=block+1,blocks=blocks,group=group,K=k,state='measuring')
      x=measure(a,group,'B',k,5 if stage=='B-pilot' else 20,2,ROOT/'raw'/f'{stage}-b{block:02d}-{group}-B-{k}')
      if not x['valid']:print('INVALID_B',block,group,k,flush=True)
     if stage=='B-pilot' and block==0:
      diag=measure(a,group,'B',10,3,0,ROOT/'raw'/f'qualification-B-reset-{group}-B-10',trace=True);assert diag['valid']
    capture(a,out/'capture-A','F-SHM' if isf else 'P0')
    capture(b,out/'capture-B','F-SHM' if isf else 'P0',pod='comm-1201-f-b-backend' if isf else None)
   except Exception as e:
    (out/'failure.json').write_text(json.dumps({'error':str(e),'traceback':traceback.format_exc()},indent=2));raise
   finally:
    with ThreadPoolExecutor(max_workers=2) as pool:
     if isf:fs=[pool.submit(f.stop,'a',out/'stop-A'),pool.submit(f.stop,'b',out/'stop-B')]
     else:fs=[pool.submit(p.halt,out/'stop-A','comm-1201-q-a'),pool.submit(p.halt,out/'stop-B','comm-1201-q-b')]
     for future in fs:future.result()
  status(stage=stage,block=block+1,blocks=blocks,state='block_complete')
 status(stage=stage,blocks=blocks,state='measurement_complete')
def validate(stage,blocks):
 rows=[]
 for block in range(blocks):
  for k in KS:
   outputs=[]
   for group in ['F-SHM','P0','P-batch']:
    path=ROOT/'raw'/f'{stage}-b{block:02d}-{group}-B-{k}/result.json';d=json.loads(path.read_text());assert d['valid'];r=next(x for x in d['events'] if x['event']=='RESULT');assert r['final_sequence']==r['measured_launches'];h=0
    for seq in range(1,r['final_sequence']+1):h=(h*1664525+seq)&0xffffffff
    assert h==r['expected_hash'];actual=next(e for e in d['events'] if e['event']=='MEASURED_GPU_STATE');assert (actual['hash'],actual['sequence'])==(h,r['final_sequence']);outputs.append((r['expected_hash'],r['final_sequence']));rows.append({'block':block,'K':k,'group':group,'hash':h,'sequence':r['final_sequence'],'correct':True})
   assert len(set(outputs))==1,(block,k,outputs)
 (ROOT/'analysis'/f'{stage}-matched-output-validation.json').write_text(json.dumps({'status':'PASS','blocks':blocks,'conditions':len(rows),'checks':'All three groups have byte-identical expected/final two-word state and sequences1..n*K after independently verified warmup and reset; Python hash recomputation','rows':rows},indent=2))
 return rows

if __name__=='__main__':
 import sys
 launch(sys.argv[1],int(sys.argv[2]));validate(sys.argv[1],int(sys.argv[2]))
