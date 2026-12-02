#!/usr/bin/env python3
"""Regenerate all tables/figures from immutable per-operation u64 records."""
import json,re,csv,sys,hashlib,math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]
STAGE=sys.argv[1] if len(sys.argv)>1 else 'main'
OUT=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'analysis'/STAGE
OUT.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.size':10,'figure.dpi':140,'svg.hashsalt':'vmweave-call-transfer-20261201'})

def savecsv(name,rows):
 if not rows:return
 keys=list(dict.fromkeys(k for row in rows for k in row))
 with (OUT/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
def stats(a):
 a=np.asarray(a,dtype=float);return {'blocks':len(a),'mean':float(a.mean()),'sd':float(a.std(ddof=1)) if len(a)>1 else 0.,'min':float(a.min()),'max':float(a.max())}
rows=[];fail=[];proof=[]
selection_path=ROOT/'analysis'/(STAGE+'-selection.json')
selection=json.loads(selection_path.read_text()) if selection_path.exists() else None
directories=[ROOT/x for x in selection['cells']] if selection else list((ROOT/'raw').glob(STAGE+'-b*'))
for d in sorted(directories):
 prefix=r'.+' if selection else re.escape(STAGE)
 m=re.fullmatch(prefix+r'-b(\d+)-(F-SHM|P0|P-batch|P-bulk)-(A|B|H2D|D2H)-(\d+)',d.name)
 if not m:continue
 base={'block':int(m[1])+1,'group':m[2],'kind':m[3],'size_or_K':int(m[4]),'raw':str(d.relative_to(ROOT))}
 p=d/'result.json'
 if not p.exists():fail.append({**base,'status':'preparation_failure'});continue
 x=json.loads(p.read_text());ev={z['event']:z for z in x['events']};r=ev.get('RESULT',{});rc=x['returncode']
 if not x['valid']:
  fail.append({**base,'status':'timeout' if rc==124 else 'correctness_failure' if rc==11 else 'path_unsupported' if rc==9 else 'preparation_failure','returncode':rc});continue
 a=np.fromfile(d/'complete.u64',dtype='<u8');sub=np.fromfile(d/'submitted.u64',dtype='<u8');noop=np.fromfile(d/'timer-loop.u64',dtype='<u8')
 assert len(a)==len(sub)==x['operations']==r['operations'] and a.min()>0
 assert int(a.sum())==r['sum_complete_ns'] and r['correct'] and not x['detailed_trace']
 if base['kind']=='B':
  assert r['logical_launches']==(r['warmup_operations']+len(a))*base['size_or_K']
  assert r['final_sequence']==(r['measured_launches'] if 'MEASUREMENT_STATE_RESET' in ev else r['logical_launches'])
  h=0
  for s in range(1,r['final_sequence']+1):h=(h*1664525+s)&0xffffffff
  assert h==r['expected_hash']
 if base['kind']=='A':assert (r['F_API_calls_delta']==len(a) if base['group']=='F-SHM' else r['P_wire_calls_after']-r['P_wire_calls_before']==len(a))
 bulk=ev['PATH_STATE']['memfd_mappings']>0
 if base['group']!='F-SHM':
  assert ev['PATH_STATE']['P_batch_env']==str(int(base['group']=='P-batch'))
  assert ev['PATH_STATE']['P_bulk_env']==str(int(base['group']=='P-bulk'))
 if base['kind'] in ['H2D','D2H'] and base['group']!='F-SHM':assert bulk==(base['group']=='P-bulk' and base['size_or_K']>=1048576)
 row={**base,'status':'measured','iterations':len(a),'warmup_iterations':r['warmup_operations'],'median_us':float(np.median(a)/1000),'p95_us':float(np.percentile(a,95)/1000),'mean_us':float(a.mean()/1000),'submitted_median_us':float(np.median(sub)/1000),'payload_GiB_s':len(a)*r['bytes']/(int(a.sum())/1e9)/2**30 if r['bytes'] else '', 'bulk_memfd':bulk,'timer_median_ns':float(np.median(noop)),'timer_p95_ns':float(np.percentile(noop,95)), 'wire_requests_measured':r['P_wire_calls_after']-r['P_wire_calls_before'],'F_API_calls_measured':r['F_API_calls_delta'],'measurement_state_reset':'MEASUREMENT_STATE_RESET' in ev,'logical_launches_total':r['logical_launches'],'logical_launches_measured':r['measured_launches'],'batch_packets_total':int(x['batch_counters'][-1][0]) if x['batch_counters'] else 0,'batch_submitted_total':int(x['batch_counters'][-1][1]) if x['batch_counters'] else 0,'single_launches_measured':r['measured_launches'] if base['group']=='P0' and base['kind']=='B' else 0,'complete_sha256':hashlib.sha256((d/'complete.u64').read_bytes()).hexdigest()}
 if base['kind']=='B' and base['group']=='P0':assert row['wire_requests_measured']==r['measured_launches']+len(a)
 if base['kind']=='B' and base['group']=='P-batch':
  assert row['batch_submitted_total']==r['logical_launches'];row['batch_packets_measured_derived']=row['wire_requests_measured']-len(a)-(r['P_health_checks_after']-r['P_health_checks_before'])
 rows.append(row)
 if base['group']=='F-SHM':
  t=(ROOT/'raw'/x['run_id']/'stdout.txt').read_text();offset=re.findall(r'proc_be_off from cmgr: (-?\d+)',t);assert offset==['0'];assert 'Error receiving mapping region' not in t
  if base['kind'] in ['H2D','D2H']:
   calls=re.search(r'ivshmem-memcpy-rpc-call-cnt:\s*(\d+)',t);assert calls  # Counter counts extra chunks (rpc_cnt-1), so zero means one RPC per copy.
  proof.append({**base,'manager_offset':0,'ivshmem_context_enabled':ev['FLYT_TRANSPORT']['ivshmem_context_enabled']})
savecsv('blocks.csv',rows);savecsv('failures.csv',fail);savecsv('flyt-path.csv',proof)
summary=[]
for key in sorted(set((r['kind'],r['size_or_K'],r['group']) for r in rows)):
 rr=[r for r in rows if (r['kind'],r['size_or_K'],r['group'])==key]
 for metric in ['median_us','p95_us','submitted_median_us']+(['payload_GiB_s'] if key[0] in ['H2D','D2H'] else []):
  summary.append({'kind':key[0],'size_or_K':key[1],'group':key[2],'metric':metric,**stats([r[metric] for r in rr])})
savecsv('summary.csv',summary)
paired=[]
for kind,size in sorted(set((r['kind'],r['size_or_K']) for r in rows)):
 comparisons=[('P0','F-SHM')]+([('P-batch','P0'),('P-batch','F-SHM')] if kind=='B' else [('P-bulk','P0'),('P-bulk','F-SHM')] if kind in ['H2D','D2H'] else [])
 for num,den in comparisons:
  for block in sorted(set(r['block'] for r in rows)):
   a=next((r for r in rows if (r['block'],r['kind'],r['size_or_K'],r['group'])==(block,kind,size,num)),None)
   b=next((r for r in rows if (r['block'],r['kind'],r['size_or_K'],r['group'])==(block,kind,size,den)),None)
   if a and b:paired.append({'block':block,'kind':kind,'size_or_K':size,'ratio':num+'/'+den,'time_ratio':a['median_us']/b['median_us'],'difference_us':a['median_us']-b['median_us']})
savecsv('paired-ratios.csv',paired)
ps=[]
for key in sorted(set((r['kind'],r['size_or_K'],r['ratio']) for r in paired)):
 rr=[r for r in paired if (r['kind'],r['size_or_K'],r['ratio'])==key]
 ps.append({'kind':key[0],'size_or_K':key[1],'ratio':key[2],**stats([r['time_ratio'] for r in rr]),'mean_difference_us':float(np.mean([r['difference_us'] for r in rr]))})
savecsv('ratio-summary.csv',ps)
legacy=[]
legacy_paths=[ROOT/x for x in selection['legacy_results']] if selection else list((ROOT/'raw').glob(STAGE+'-legacy-E4-*/result.json'))
for p in sorted(legacy_paths):
 x=json.loads(p.read_text());r=x['results']['A'];legacy.append({'block':x['block']+1,'group':x['group'],'direction':x['kind'],'valid':x['valid'],**{k:v for k,v in r.items() if isinstance(v,(str,int,float,bool))},'raw':str(p.parent.relative_to(ROOT))})
savecsv('legacy-E4-blocks.csv',legacy)
# All error bars represent sample SD between independent blocks, never individual calls.
def lookup(kind,size,group,metric):return next(r for r in summary if (r['kind'],r['size_or_K'],r['group'],r['metric'])==(kind,size,group,metric))
def finish(fig,name):
 fig.tight_layout();fig.savefig(OUT/(name+'.png'),dpi=180);fig.savefig(OUT/(name+'.svg'),metadata={'Date':None});plt.close(fig)
if rows:
 n=len(set(r['block'] for r in rows));caption=f'{STAGE}: n={n} independent paired blocks; bars = between-block SD'
 fig,ax=plt.subplots(figsize=(6.5,4));gg=['F-SHM','P0'];ss=[lookup('A',0,g,'median_us') for g in gg]
 ax.bar(gg,[r['mean'] for r in ss],yerr=[r['sd'] for r in ss],capsize=5,color=['#2878b5','#df6937']);ax.set_ylabel('Guest call round trip (µs)');ax.set_title('cudaGetDeviceCount: mean of block medians\n'+caption,fontsize=10);ax.set_xlabel('F: backend returns virtual count 1; P: calls CUDA query',fontsize=8);finish(fig,'A-round-trip')
 fig,axes=plt.subplots(1,2,figsize=(12,4.5));ks=[1,10,100,1000]
 for g in ['F-SHM','P0','P-batch']:
  ss=[lookup('B',k,g,'median_us') for k in ks];axes[0].errorbar(ks,[r['mean']/1000 for r in ss],yerr=[r['sd']/1000 for r in ss],marker='o',capsize=3,label=g)
 for g in ['P0/F-SHM','P-batch/P0','P-batch/F-SHM']:
  ss=[next(r for r in ps if (r['kind'],r['size_or_K'],r['ratio'])==('B',k,g)) for k in ks];axes[1].errorbar(ks,[r['mean'] for r in ss],yerr=[r['sd'] for r in ss],marker='o',capsize=3,label=g)
 for ax in axes:ax.set_xscale('log');ax.set_yscale('log');ax.set_xlabel('Consecutive launches K');ax.legend();ax.grid(alpha=.2)
 axes[0].set_ylabel('First launch → final GPU sync (ms)');axes[1].set_ylabel('Paired completion-time ratio');axes[1].axhline(1,color='gray',ls='--');fig.suptitle(caption,fontsize=10);finish(fig,'B-completion-and-ratios')
 fig,axes=plt.subplots(1,2,figsize=(12,4.5));sizes=[4096,65536,1048576,16777216,67108864]
 for ax,d in zip(axes,['H2D','D2H']):
  for g in ['F-SHM','P0','P-bulk']:
   ss=[lookup(d,s,g,'payload_GiB_s') for s in sizes];ax.errorbar(sizes,[r['mean'] for r in ss],yerr=[r['sd'] for r in ss],marker='o',capsize=3,label=g)
  ax.axvspan(1048576,67108864,color='green',alpha=.08,label='P-bulk: observed memfd');ax.set_xscale('log',base=2);ax.set_xticks(sizes,['4 KiB','64 KiB','1 MiB','16 MiB','64 MiB']);ax.set_ylabel('Payload / completed-copy time (GiB/s)');ax.set_title(d);ax.grid(alpha=.2);ax.legend(fontsize=8)
 fig.suptitle(caption,fontsize=10);finish(fig,'C-size-throughput')
(OUT/'validation.json').write_text(json.dumps({'stage':STAGE,'valid_cells':len(rows),'failed_cells':len(fail),'independent_blocks':len(set(r['block'] for r in rows)),'legacy_valid':sum(r['valid'] for r in legacy),'minimum_operation_median_over_timer_median':min(r['median_us']*1000/r['timer_median_ns'] for r in rows) if rows else None,'timer_median_ns_range':[min(r['timer_median_ns'] for r in rows),max(r['timer_median_ns'] for r in rows)] if rows else [],'raw_checks':'u64 length, positive durations, sums, correctness result, rolling kernel hash recomputed, exact A request counts, memfd size threshold, F offset zero + transport state; separate RPC439 traces prove SHM control path','statistics':'Each block median/p95 uses NumPy linear quantile; group summary arithmetic mean and sample SD across block statistics. Ratios computed within matching blocks before averaging. Throughput uses total payload / sum of completed-operation intervals.','error_bars':'Sample SD across independent blocks, not CI; within-block iterations are not independent replication.'},indent=2))
print(json.dumps({'stage':STAGE,'valid_cells':len(rows),'failed_cells':len(fail),'legacy_valid':sum(r['valid'] for r in legacy),'output':str(OUT)}))
