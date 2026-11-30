import pathlib,json,csv,statistics
R=pathlib.Path(__file__).resolve().parents[1];out=R/'analysis/main';out.mkdir(exist_ok=True)
def write(name,rows):
 (out/(name+'.json')).write_text(json.dumps(rows,indent=2))
 if rows:
  fields=list(dict.fromkeys(k for row in rows for k in row));f=(out/(name+'.csv')).open('w',newline='');w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows);f.close()
rows=[]
for p in sorted((R/'raw').glob('main-E4-b*/result.json')):
 x=json.loads(p.read_text())
 for side,r in x['results'].items():
  seconds=r['elapsed_ns']/1e9;rate=r['iterations']/seconds;throughput=rate*2*r['gemm_n']**3/1e9 if x['kind']=='compute' else rate*r['bytes_per_transfer']/2**30
  rows.append({'block':x['block'],'group':x['group'],'kind':x['kind'],'configuration':x['configuration'],'side':side,'valid':x['valid'],'iterations':r['iterations'],'elapsed_s':seconds,'mean_operation_ms':seconds/r['iterations']*1000,'throughput':throughput,'unit':'GFLOP/s' if x['kind']=='compute' else 'GiB/s','host_observed_overlap_s':x['host_observed_overlap_s'],'gpu_clock_overlap_s':x.get('gpu_clock_overlap_s'),'max_absolute_error':r['max_absolute_error'],'result_file':str(p.relative_to(R))})
write('E4-cells',rows);ratios=[]
for x in rows:
 if x['configuration']!='AB' or not x['valid']:continue
 match=[y for y in rows if y['valid'] and (y['block'],y['group'],y['kind'],y['side'],y['configuration'])==(x['block'],x['group'],x['kind'],x['side'],x['side'])]
 if len(match)!=1:continue
 y=match[0];ratios.append({'block':x['block'],'group':x['group'],'kind':x['kind'],'side':x['side'],'throughput_retention':x['throughput']/y['throughput'],'operation_time_increase':x['mean_operation_ms']/y['mean_operation_ms'],'solo_result':y['result_file'],'concurrent_result':x['result_file'],'host_observed_overlap_s':x['host_observed_overlap_s'],'gpu_clock_overlap_s':x['gpu_clock_overlap_s']})
write('E4-paired-ratios',ratios);summary=[]
for group in sorted(set(x['group'] for x in ratios)):
 for kind in ['compute','H2D','D2H']:
  for side in ['A','B']:
   r=[x for x in ratios if (x['group'],x['kind'],x['side'])==(group,kind,side)]
   for metric in ['throughput_retention','operation_time_increase']:
    v=[x[metric] for x in r]
    if v:summary.append({'group':group,'kind':kind,'side':side,'metric':metric,'n_independent_blocks':len(v),'mean':statistics.mean(v),'sd':statistics.stdev(v) if len(v)>1 else None,'min':min(v),'max':max(v)})
write('E4-summary',summary);print(json.dumps({'E4_VM_cells':len(rows),'paired_ratios':len(ratios)}))
