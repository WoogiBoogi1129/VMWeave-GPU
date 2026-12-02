from pathlib import Path
import json,csv,statistics,sys
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from analyze_cell import analyze
ROOT=Path(__file__).resolve().parents[1];stage=sys.argv[1] if len(sys.argv)>1 else 'main';OUT=Path(sys.argv[2]) if len(sys.argv)>2 else ROOT/'analysis'/stage;OUT.mkdir(parents=True,exist_ok=True)
blocks=10 if stage=='main' else 3;rows=[];samples=[]
groups=['F-SHM','P0','P-bulk'];dirs=['H2D','D2H']
def csvwrite(name,rr):
 keys=list(dict.fromkeys(k for row in rr for k in row))
 with (OUT/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rr)
def stats(x):return dict(n=len(x),mean=statistics.mean(x),sd=statistics.stdev(x) if len(x)>1 else 0,min=min(x),max=max(x))
for b in range(blocks):
 for g in groups:
  for d in dirs:
   for mode in ['baseline','profile']:
    p=ROOT/'raw'/f'{stage}-b{b:02d}-{g}-{d}-{mode}';r=analyze(p);rows.append(dict(block=b+1,mode=mode,raw=str(p.relative_to(ROOT)),**r));detail=json.loads((p/'stage-analysis.json').read_text())
    samples += [dict(block=b+1,group=g,direction=d,mode=mode,iteration=i+1,**s) for i,s in enumerate(detail['samples'])]
csvwrite('blocks.csv',rows);csvwrite('per-copy-stages.csv',samples)
summary=[];pairs=[];overhead=[]
for g in groups:
 for d in dirs:
  for mode in ['baseline','profile']:
   rr=[r for r in rows if r['group']==g and r['direction']==d and r['mode']==mode]
   metrics=[k for k in rr[0] if k.endswith('_ms') or k=='throughput_GiB_s']
   for k in metrics:summary.append(dict(group=g,direction=d,mode=mode,metric=k,**stats([r[k] for r in rr])))
  pp=[]
  for b in range(1,blocks+1):
   baseline=next(r for r in rows if (r['block'],r['group'],r['direction'],r['mode'])==(b,g,d,'baseline'));profile=next(r for r in rows if (r['block'],r['group'],r['direction'],r['mode'])==(b,g,d,'profile'))
   v=profile['end_to_end_ms']/baseline['end_to_end_ms'];pp.append(v);pairs.append(dict(block=b,group=g,direction=d,profile_over_baseline=v,difference_ms=profile['end_to_end_ms']-baseline['end_to_end_ms']))
  overhead.append(dict(group=g,direction=d,**stats(pp)))
csvwrite('summary.csv',summary);csvwrite('overhead-blocks.csv',pairs);csvwrite('overhead-summary.csv',overhead)
sync_rows=[]
for r in rows:
 if r['mode']!='profile' or r['group']=='F-SHM':continue
 path=ROOT/r['raw'];events=[]
 for line in (ROOT/'trace-jobs'/(path.name+'.job.out')).read_text().splitlines():
  t=line.split(',')
  if t[0] in ['COPY','SYNC']:events.append(dict(kind=t[0],pid=int(t[1]),direction=int(t[3]),start=int(t[5]),end=int(t[6]),rc=int(t[7])))
 copies=sorted((e for e in events if e['kind']=='COPY'),key=lambda e:e['start']);syncs=[e for e in events if e['kind']=='SYNC'];direction=1 if r['direction']=='H2D' else 2
 chosen=[e for e in copies if e['direction']==direction];offset=(r['warmup']+(direction==1))*4;chosen=chosen[offset:offset+r['operations']*4]
 durations=[]
 for i in range(r['operations']):
  last=chosen[i*4+3];next_start=min((e['start'] for e in copies if e['start']>last['end']),default=float('inf'))
  ss=sorted((e for e in syncs if e['pid']==last['pid'] and last['end']<=e['start']<next_start),key=lambda e:e['start']);assert ss and ss[0]['rc']==0
  durations.append((ss[0]['end']-ss[0]['start'])/1e6)
 sync_rows.append(dict(block=r['block'],group=r['group'],direction=r['direction'],calls=len(durations),worker_final_sync_mean_ms=statistics.mean(durations)))
csvwrite('worker-sync-blocks.csv',sync_rows)
sync_summary=[]
for g in ['P0','P-bulk']:
 for d in dirs:sync_summary.append(dict(group=g,direction=d,**stats([r['worker_final_sync_mean_ms'] for r in sync_rows if r['group']==g and r['direction']==d])))
csvwrite('worker-sync-summary.csv',sync_summary)
def get(g,d,m,mode='profile'):return next(r for r in summary if (r['group'],r['direction'],r['metric'],r['mode'])==(g,d,m,mode))
plt.rcParams.update({'svg.hashsalt':'vmweave-stage-20261202','font.size':9})
def save(fig,name):fig.savefig(OUT/(name+'.png'),dpi=180);fig.savefig(OUT/(name+'.svg'),metadata={'Date':None});plt.close(fig)
components=[('guest_other_and_final_sync_ms','Guest marshalling + final sync'),('pre_send_ms','Client pre-send / memfd fill'),('request_handoff_ms','Guest → Broker handoff'),('broker_pre_native_ms','Broker request preparation'),('broker_post_native_ms','Broker response preparation'),('response_return_ms','Broker → Guest return'),('broker_native_minus_worker_ms','Transport / IPC / wait remainder'),('worker_handler_other_ms','Worker handler other'),('worker_cuda_ms','Worker CUDA memcpy'),('guest_rpc_shm_sync_residual_ms','FLYT Guest / RPC / SHM / sync remainder')]
fig,axes=plt.subplots(1,2,figsize=(13,6.7));colors=plt.get_cmap('tab10').colors
for ax,d in zip(axes,dirs):
 bottom=np.zeros(3)
 for j,(key,label) in enumerate(components):
  vv=[]
  for g in groups:
   matched=[r for r in summary if r['group']==g and r['direction']==d and r['mode']=='profile' and r['metric']==key];vv.append(matched[0]['mean'] if matched else 0)
  ax.bar(groups,vv,bottom=bottom,label=label,color=colors[j]);bottom+=vv
 expected=[get(g,d,'end_to_end_mean_ms')['mean'] for g in groups];assert np.allclose(bottom,expected,atol=1e-7)
 ax.errorbar(groups,expected,yerr=[get(g,d,'end_to_end_mean_ms')['sd'] for g in groups],fmt='none',ecolor='black',capsize=4);ax.set_title(d);ax.set_ylabel('64 MiB completion time (ms)');ax.grid(axis='y',alpha=.2)
handles,labels=axes[0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=2,fontsize=8)
fig.suptitle(f'{stage}: n={blocks} independent paired blocks; stages = block means\nWhiskers = between-block SD of total profiled completion time',fontsize=10);fig.tight_layout(rect=(0,.24,1,.91));save(fig,'stage-breakdown')
fig,axes=plt.subplots(1,2,figsize=(10,4.5))
for ax,d in zip(axes,dirs):
 rr=[get(g,d,'worker_cuda_ms') for g in groups];ax.bar(groups,[r['mean'] for r in rr],yerr=[r['sd'] for r in rr],capsize=4,color=['#2878b5','#df6937','#40a64d']);ax.set_ylabel('Worker CUDA memcpy duration (ms / 64 MiB)');ax.set_title(d);ax.grid(axis='y',alpha=.2)
fig.suptitle(f'n={blocks} independent paired blocks; bars = between-block SD; profiled API duration',fontsize=10);fig.tight_layout();save(fig,'worker-copy')
fig,ax=plt.subplots(figsize=(10,4.5));labels=[]
for i,r in enumerate(overhead):
 vals=[p['profile_over_baseline'] for p in pairs if p['group']==r['group'] and p['direction']==r['direction']];ax.scatter([i]*len(vals),vals,s=13,alpha=.5,color='#2878b5');ax.errorbar(i,r['mean'],yerr=r['sd'],fmt='o',color='black',capsize=4);labels.append(r['group']+'\n'+r['direction'])
ax.set_xticks(range(len(labels)),labels);ax.axhline(1,color='gray',ls='--');ax.set_ylabel('Profile / baseline paired median-time ratio');ax.set_title(f'n={blocks} independent paired blocks; dots = blocks; whiskers = SD\nIncludes run-to-run variation as well as instrumentation effects');ax.grid(axis='y',alpha=.2);fig.tight_layout();save(fig,'instrumentation-overhead')
(OUT/'validation.json').write_text(json.dumps({'status':'PASS','blocks':blocks,'cells':len(rows),'copies':len(samples),'profile_copies':sum(x['mode']=='profile' for x in samples),'exact_stage_sum':True,'no_cross_machine_timestamp_subtraction':True,'stage_statistic':'Mean within each block, then mean/sampleSD across independent blocks. Overhead uses within-block median ratios.','figures':'stage-breakdown, worker-copy, instrumentation-overhead; PNG and SVG'},indent=2))
print(OUT)
