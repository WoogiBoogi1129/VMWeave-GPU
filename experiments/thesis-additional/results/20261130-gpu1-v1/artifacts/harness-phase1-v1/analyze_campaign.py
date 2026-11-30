"""Block-level summaries only. Pilot and qualification never pooled with main."""
import pathlib,json,csv,statistics,sys,numpy as np
R=pathlib.Path(__file__).resolve().parents[1];stage=sys.argv[1] if len(sys.argv)>1 else 'main';out=R/'analysis'/stage;out.mkdir(exist_ok=True)
def write(name,rows):
 (out/(name+'.json')).write_text(json.dumps(rows,indent=2))
 if rows:
  keys=list(dict.fromkeys(k for r in rows for k in r));f=(out/(name+'.csv')).open('w',newline='');w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows);f.close()
def stats(values):return {'n_independent_blocks':len(values),'mean':float(np.mean(values)),'sd':float(np.std(values,ddof=1)) if len(values)>1 else None,'min':min(values),'max':max(values)}
e1=[];excluded=[]
for p in sorted((R/'raw').glob(stage+'-E1-*/result.json')):
 x=json.loads(p.read_text());r={'block':x['block'],'group':x['group'],'workload':x['workload'],'run_id':x['command_run_id'],'result_file':str(p.relative_to(R)),'valid':x['valid']}
 if not x['valid']:excluded.append(r);continue
 r['seconds']=next(a['seconds'] for a in x['samples'] if not a['warmup']);e1.append(r)
write('E1-blocks',e1);write('E1-invalid',excluded);summary=[];ratios=[]
for workload in ['nw','lu','srad','sc']:
 for group in ['N','F-SHM','P0']:
  values=[x['seconds'] for x in e1 if x['workload']==workload and x['group']==group]
  if values:summary.append(dict(workload=workload,group=group,unit='seconds',**stats(values)))
 for a,b in [('F-SHM','N'),('P0','N'),('P0','F-SHM')]:
  da={x['block']:x for x in e1 if x['workload']==workload and x['group']==a};db={x['block']:x for x in e1 if x['workload']==workload and x['group']==b}
  for block in sorted(da.keys()&db.keys()):ratios.append({'workload':workload,'numerator':a,'denominator':b,'block':block,'ratio':da[block]['seconds']/db[block]['seconds'],'numerator_run':da[block]['run_id'],'denominator_run':db[block]['run_id']})
write('E1-summary',summary);write('E1-paired-ratios',ratios);rr=[]
for w in ['nw','lu','srad','sc']:
 for a,b in [('F-SHM','N'),('P0','N'),('P0','F-SHM')]:
  v=[x['ratio'] for x in ratios if (x['workload'],x['numerator'],x['denominator'])==(w,a,b)]
  if v:rr.append(dict(workload=w,numerator=a,denominator=b,**stats(v)))
write('E1-ratio-summary',rr)
batch=[]
for p in sorted((R/'raw').glob(stage+'-E5b-*/result.json')):
 x=json.loads(p.read_text());r={'block':x['block'],'group':x['group'],'K':x['K'],'valid':x['valid'],'run_id':x['command_run_id']}
 if x['valid']:
  ev=next(a for a in x['events'] if a.get('event')=='RESULT');files=list(p.parent.glob('*.u64'));assert len(files)==1;samples=np.fromfile(files[0],dtype='<u8');assert len(samples)==ev['completed'];r.update(mean_ns=float(samples.mean()),operations=len(samples),elapsed_ns=ev['elapsed_ns'],client_cpu_ns=ev['client_cpu_ns'],packets=int(x['batch_counters'][-1][0]) if x['batch_counters'] else None,submitted=int(x['batch_counters'][-1][1]) if x['batch_counters'] else None)
 batch.append(r)
write('E5b-blocks',batch);bs=[]
for K in [1,10,100,1000]:
 for g in ['P0','P1']:
  v=[x['mean_ns'] for x in batch if x['K']==K and x['group']==g and x['valid']]
  if v:bs.append(dict(K=K,group=g,unit='ns/op including final CUDA synchronization',**stats(v)))
write('E5b-summary',bs)
br=[]
for k in [1,10,100,1000]:
 a={x['block']:x for x in batch if x['K']==k and x['group']=='P0' and x['valid']};b={x['block']:x for x in batch if x['K']==k and x['group']=='P1' and x['valid']}
 for block in sorted(a.keys()&b.keys()):br.append({'K':k,'block':block,'P1_to_P0_time_ratio':b[block]['mean_ns']/a[block]['mean_ns'],'P0_run':a[block]['run_id'],'P1_run':b[block]['run_id']})
write('E5b-paired-ratios',br)
write('E5b-ratio-summary',[dict(K=k,**stats([x['P1_to_P0_time_ratio'] for x in br if x['K']==k])) for k in [1,10,100,1000] if any(x['K']==k for x in br)])
service=[]
for p in sorted((R/'raw').glob(stage+'-E2-*/result.json')):
 x=json.loads(p.read_text())
 for c in x['cells']:service.append(dict(group=x['group'],block=x['block'],result_file=str(p.relative_to(R)),**c))
write('E2-blocks',service);ss=[]
for group in sorted(set(x['group'] for x in service)):
 for load in sorted(set(x['load_rps'] for x in service)):
  rows=[x for x in service if x['group']==group and x['load_rps']==load and x['valid_accuracy']]
  for metric in ['success_throughput_rps','latency_mean_ms','latency_p95_ms','latency_p99_ms']:
   v=[x[metric] for x in rows]
   if v:ss.append(dict(group=group,load_rps=load,metric=metric,requests=sum(x['requests'] for x in rows),transport_errors=sum(x['transport_errors'] for x in rows),**stats(v)))
write('E2-summary',ss)
print(json.dumps({'stage':stage,'E1_valid_cells':len(e1),'E1_invalid_cells':len(excluded),'E5b_cells':len(batch),'E2_cells':len(service),'outputs':str(out)},indent=2))
