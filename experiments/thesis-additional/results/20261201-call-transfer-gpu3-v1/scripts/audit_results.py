"""Independent standard-library arithmetic audit, plus regenerated artifact comparison."""
from pathlib import Path
import csv,json,array,statistics,math,hashlib,subprocess
ROOT=Path(__file__).resolve().parents[1]
PYTHON='/home/ubuntu/taeuk/thesis-experiments/20261130-gpu1-v1/build/analysis-venv/bin/python'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
audit=ROOT/'analysis/recreated';subprocess.run([PYTHON,str(ROOT/'scripts/analyze.py'),'main',str(audit)],check=True)
original=ROOT/'analysis/main';checks={}
for p in sorted(original.iterdir()):
 if p.is_file():checks[p.name]=digest(p)==digest(audit/p.name)
assert all(checks.values()),checks
rows=list(csv.DictReader((original/'blocks.csv').open()));lookup={}
kernel_outputs={}
for r in rows:
 a=array.array('Q');a.frombytes((ROOT/r['raw']/'complete.u64').read_bytes());a=sorted(a);m=statistics.median(a)/1000
 assert math.isclose(m,float(r['median_us']),rel_tol=1e-13)
 q=(len(a)-1)*.95;i=math.floor(q);p95=(a[i]+(a[min(i+1,len(a)-1)]-a[i])*(q-i))/1000
 assert math.isclose(p95,float(r['p95_us']),rel_tol=1e-13)
 if r['payload_GiB_s']:assert math.isclose(len(a)*int(r['size_or_K'])/sum(a)*1e9/(2**30),float(r['payload_GiB_s']),rel_tol=1e-13)
 lookup[(r['block'],r['group'],r['kind'],r['size_or_K'])]=m
 if r['kind']=='B':
  record=json.loads((ROOT/r['raw']/'result.json').read_text())
  events={e['event']:e for e in record['events']}
  assert 'MEASUREMENT_STATE_RESET' in events
  sequence=int(r['iterations'])*int(r['size_or_K']);h=0
  for i in range(1,sequence+1):h=(h*1664525+i)&0xffffffff
  actual=events['MEASURED_GPU_STATE'];assert (actual['hash'],actual['sequence'])==(h,sequence)
  kernel_outputs.setdefault((r['block'],r['size_or_K']),[]).append((actual['hash'],actual['sequence']))
assert len(kernel_outputs)==40 and all(len(v)==3 and len(set(v))==1 for v in kernel_outputs.values())
ratios=list(csv.DictReader((original/'paired-ratios.csv').open()))
assert len(ratios)==430
for r in ratios:
 num,den=r['ratio'].split('/');x=lookup[r['block'],num,r['kind'],r['size_or_K']]/lookup[r['block'],den,r['kind'],r['size_or_K']]
 assert math.isclose(x,float(r['time_ratio']),rel_tol=1e-13)
assert len(rows)==440 and len(set(r['block'] for r in rows))==10
(ROOT/'analysis/independent-audit.json').write_text(json.dumps({'status':'PASS','raw_cells_independently_recomputed':len(rows),'paired_ratios_independently_recomputed':len(ratios),'B_matched_output_triplets_independently_checked':len(kernel_outputs),'recreated_artifact_hash_equality':checks},indent=2))
print('PASS independent arithmetic and byte-identical regeneration')
