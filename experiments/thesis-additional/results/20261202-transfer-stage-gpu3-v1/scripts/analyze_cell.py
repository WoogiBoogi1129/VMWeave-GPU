"""Match copies by direction, exact payload and order; never subtract host/guest timestamps."""
from pathlib import Path
import json,csv,array,statistics
SIZE=67108864
def payload_groups(rows,dir):
 result=[];current=[];size=0
 for r in rows:
  if r['direction']!=dir:continue
  current.append(r);size+=r['bytes'];assert size<=SIZE,(size,r)
  if size==SIZE:result.append(current);current=[];size=0
 assert not current
 return result
def analyze(path):
 path=Path(path);ROOT=path.parents[1];d=json.loads((path/'result.json').read_text());assert d['valid']
 ev={e['event']:e for e in d['events']};r=ev['RESULT'];n=r['operations'];warm=r['warmup_operations'];direction=1 if d['kind']=='H2D' else 2
 a=array.array('Q');a.frombytes((path/'complete.u64').read_bytes());assert len(a)==n and min(a)>0 and sum(a)==r['sum_complete_ns']
 base={'group':d['group'],'direction':d['kind'],'profile':d['profile_enabled'],'operations':n,'warmup':warm,'end_to_end_ms':statistics.median(a)/1e6,'end_to_end_mean_ms':statistics.mean(a)/1e6,'throughput_GiB_s':n*SIZE/sum(a)*1e9/2**30}
 if not d['profile_enabled']:
  (path/'stage-analysis.json').write_text(json.dumps({'valid':True,'summary':base,'samples':[{'end_to_end_ms':v/1e6} for v in a]},indent=2));return base
 job=ROOT/'trace-jobs'/(path.name+'.job');raw=Path(str(job)+'.out').read_text();err=Path(str(job)+'.err').read_text()
 assert 'lost' not in err.lower() and 'lost' not in raw.lower(),err
 native=[];handlers=[]
 for line in raw.splitlines():
  p=line.split(',')
  if p[0] not in ['COPY','DISPATCH','HANDLER']:continue
  kind,pid,tid,k,b,s,e,rc=p;row=dict(kind=kind,pid=int(pid),tid=int(tid),direction=int(k),bytes=int(b),start=int(s),end=int(e),rc=int(rc));assert row['end']>=row['start']
  if kind=='COPY':assert row['rc']==0;native.append(row)
  else:
   assert row['rc']==(1 if kind=='HANDLER' else 0);handlers.append(row)
 native.sort(key=lambda z:z['start']);handlers.sort(key=lambda z:z['start'])
 assert len(handlers)==len(native),(len(handlers),len(native))
 for c,h in zip(native,handlers):
  assert c['pid']==h['pid'] and c['tid']==h['tid'] and h['start']<=c['start']<=c['end']<=h['end'],(c,h)
  c['handler_ns']=h['end']-h['start'];c['cuda_ns']=c['end']-c['start']
 # Every 64MiB copy has the same direction-specific sequence. Initial H2D and final verification are excluded.
 expected_h2d=(1+warm+n) if direction==1 else 1
 expected_d2h=1 if direction==1 else warm+n
 assert sum(x['bytes'] for x in native if x['direction']==1)==expected_h2d*SIZE
 assert sum(x['bytes'] for x in native if x['direction']==2)==expected_d2h*SIZE
 ng=payload_groups(native,direction);skip=warm+(1 if direction==1 else 0);selected=ng[skip:skip+n];assert len(selected)==n
 client=broker=None
 if d['group']!='F-SHM':
  client=[{k:int(v) for k,v in z.items()} for z in csv.DictReader((path/'client.csv').open())]
  files=list(path.glob('vmw-stage-broker-*.json'));assert len(files)==1,files;broker=json.loads(files[0].read_text())
  assert len(client)==len(broker)==len(native),(len(client),len(broker),len(native))
  for c,b,w in zip(client,broker,native):
   assert c['direction']==b['direction']==w['direction'] and c['bytes']==b['bytes']==w['bytes']
   assert c['rc']==b['rc']==0
   assert c['start_ns']<=c['send_ns']<=b['received_ns']<=b['native_start_ns']<=b['native_end_ns']<=b['ready_ns']<=c['end_ns'],(c,b)
   c.update(pre_send_ns=c['send_ns']-c['start_ns'],request_handoff_ns=b['received_ns']-c['send_ns'],broker_pre_native_ns=b['native_start_ns']-b['received_ns'],broker_native_ns=b['native_end_ns']-b['native_start_ns'],broker_post_native_ns=b['ready_ns']-b['native_end_ns'],response_return_ns=c['end_ns']-b['ready_ns'])
  cg=payload_groups(client,direction)[skip:skip+n]
 samples=[]
 for i,ww in enumerate(selected):
  z={'end_to_end_ms':a[i]/1e6,'worker_cuda_ms':sum(x['cuda_ns'] for x in ww)/1e6,'worker_handler_ms':sum(x['handler_ns'] for x in ww)/1e6,'worker_chunks':len(ww)}
  z['worker_handler_other_ms']=z['worker_handler_ms']-z['worker_cuda_ms']
  if client is not None:
   cc=cg[i];assert sum(x['bytes'] for x in cc)==SIZE
   keys=['pre_send','request_handoff','broker_pre_native','broker_native','broker_post_native','response_return']
   for key in keys:z[key+'_ms']=sum(x[key+'_ns'] for x in cc)/1e6
   z['client_exchange_ms']=sum(x['end_ns']-x['start_ns'] for x in cc)/1e6
   assert abs(sum(z[k+'_ms'] for k in keys)-z['client_exchange_ms'])<1e-6
   z['guest_other_and_final_sync_ms']=z['end_to_end_ms']-z['client_exchange_ms']
   z['broker_native_minus_worker_ms']=z['broker_native_ms']-z['worker_handler_ms']
   assert z['guest_other_and_final_sync_ms']>=0 and z['broker_native_minus_worker_ms']>=0,z
  else:
   z['guest_rpc_shm_sync_residual_ms']=z['end_to_end_ms']-z['worker_handler_ms'];assert z['guest_rpc_shm_sync_residual_ms']>=0
  samples.append(z)
 for key in samples[0]:
  if key!='end_to_end_ms':base[key]=statistics.mean([x[key] for x in samples])
 (path/'stage-analysis.json').write_text(json.dumps({'valid':True,'summary':base,'samples':samples,'checks':{'exact_payload_counts':True,'copy_handler_nesting':True,'guest_same_clock_order':client is not None,'host_guest_timestamp_subtraction':False,'trace_lost_events':False}},indent=2))
 return base
if __name__=='__main__':
 import sys
 print(json.dumps(analyze(sys.argv[1]),indent=2))
