"""Summarize independent VM generations and host-monotonic reclaim observations."""
import pathlib,json,csv,statistics
R=pathlib.Path(__file__).resolve().parents[1];out=R/'analysis/main';out.mkdir(exist_ok=True)
def write(name,rows):
 (out/(name+'.json')).write_text(json.dumps(rows,indent=2))
 if rows:
  fields=list(dict.fromkeys(k for row in rows for k in row));f=(out/(name+'.csv')).open('w',newline='');w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows);f.close()
e3=[];mem=[]
for p in sorted((R/'raw').glob('main-E3-*/result.json')):
 x=json.loads(p.read_text());row={k:v for k,v in x.items() if not k.startswith('identity') and k!='validation'};row['result_file']=str(p.relative_to(R));v=x.get('validation',{});row.update({k:v[k] for k in ['B_checks','B_all_correct','B_errors'] if k in v})
 b=p.parent/'pressure/protected-B/events.jsonl'
 if b.exists():
  checks=[json.loads(l) for l in b.read_text().splitlines() if json.loads(l)['label']=='concurrent_check'];lat=[(c['end_ns']-c['start_ns'])/1e6 for c in checks]
  row.update(B_check_mean_ms=statistics.mean(lat) if lat else None,B_check_max_ms=max(lat) if lat else None)
 e3.append(row)
 for events in p.parent.rglob('events.jsonl'):
  identity=json.loads((events.parent/'context.json').read_text())['identity']
  for line in events.read_text().splitlines():
   e=json.loads(line);r=e['response'];m={'cell':p.parent.name,'participant':events.parent.name,'seq':e['seq'],'label':e['label'],'host_ns':e['start_ns'],'roundtrip_ms':(e['end_ns']-e['start_ns'])/1e6,**r};obs=e.get('observation',{});m['observation_json']=json.dumps(obs);m['worker_uid']=identity['worker_uid'];m['worker_pod']=identity['worker'];m['guest_accounted_used_bytes']=r['total']-r['free']
   gpu=obs.get('gpu',{}).get('stdout','').strip().split(',')
   if len(gpu)>=2:
    try:m['nvml_device_mib']=float(gpu[1])
    except ValueError:pass
   own=[]
   for line2 in obs.get('processes',{}).get('stdout','').splitlines():
    fields=[x.strip() for x in line2.split(',')];cg=obs.get('pid_cgroups',{}).get(fields[0],{}).get('cgroup','')
    if identity['worker_uid'].replace('-','_') in cg.replace('-','_'):
     try:own.append((fields[0],float(fields[-1])))
     except ValueError:pass
   if own:m['nvml_own_worker_pids']=','.join(x[0] for x in own);m['nvml_own_worker_mib']=sum(x[1] for x in own)
   for metric in obs.get('hami',[]):
    if 'pod="'+identity['worker']+'"' in metric:
     for name in ['hami_vgpu_memory_used_bytes','hami_vgpu_memory_limit_bytes','hami_vgpu_memory_buffer_bytes','hami_vgpu_memory_context_bytes']:
      if metric.startswith(name+'{'):
       try:m[name]=float(metric.rsplit(' ',1)[1])
       except ValueError:pass
   mem.append(m)
write('E3-cells',e3);write('E3-memory-observations',mem)
e5=[];eventrows=[]
for d in sorted((R/'raw').glob('main-E5a-*')):
 active='active' in d.name;context=json.loads((d/'result.json' if active else d/'context.json').read_text());folder=d/'reclaim' if active else d
 rows=[json.loads(l) for l in (folder/'timeline.jsonl').read_text().splitlines()];before=json.loads((folder/'before.json').read_text());request=rows[0]['request_ns'];initialpids=set()
 # The prior exclusive generation may have no GPU context after orderly clients exited.
 for s in before.get('gpu_processes',rows[0]['gpu_processes']).splitlines():
  if s.strip():initialpids.add(s.split(',')[0].strip())
 def of(r,kind):return [x for x in r['objects'] if x['kind']==kind]
 predicates={
 'VMI_absent':lambda r:not of(r,'VirtualMachineInstance'),
 'Worker_absent':lambda r:not [x for x in of(r,'Pod') if x['metadata']['name'].endswith('-worker')],
 'Attachments_detached_or_absent':lambda r:all(x.get('status',{}).get('phase')=='Detached' for x in of(r,'ChannelAttachment')),
 'Reclaim_authorization_record_seen':lambda r:any(x.get('status',{}).get('reclamation') and x['status']['reclamation'].get('authorization') for x in of(r,'SharedMemoryChannel')),
 'Reclaim_completion_record_seen':lambda r:any(x.get('status',{}).get('completion') for x in of(r,'SharedMemoryChannel')),
 'Channel_reclaim_acknowledged':lambda r:any(x.get('status',{}).get('phase') in ['Reclaimed','Stopped'] for x in of(r,'SharedMemoryChannel')),
 'Shared_files_empty':lambda r:not r['shared_files'],
 'Recorded_GPU_PIDs_absent':lambda r:not initialpids.intersection(s.split(',')[0].strip() for s in r['gpu_processes'].splitlines()),
 'All_owned_resources_stopped':lambda r:not of(r,'VirtualMachineInstance') and not of(r,'Pod') and not of(r,'ChannelAttachment') and not r['shared_files'] and any(x.get('status',{}).get('phase')=='Stopped' for x in of(r,'SharedMemoryChannel'))}
 found={}
 for name,predicate in predicates.items():
  for index,r in enumerate(rows):
   if predicate(r):
    previous=request if index==0 else rows[index-1]['monotonic_ns'];upper=r['observation_end_ns'];event={'cell':d.name,'event':name,'lower_s':(previous-request)/1e9,'upper_s':(upper-request)/1e9,'uncertainty_s':(upper-previous)/1e9,'first_sample_already_true':index==0};found[name]=event;eventrows.append(event);break
 follow=R/'raw'/f"main-followup-b{context['followup_block']}.json";f=json.loads(follow.read_text()) if follow.exists() else {};result=json.loads((folder/'result.json').read_text());e5.append({'block':context['block'],'mode':context['mode'],'result_file':str((folder/'result.json').relative_to(R)),'complete':result['complete'],'elapsed_to_observed_complete_s':result['elapsed_s'],'followup_passed':f.get('passed',False),'recorded_GPU_PIDs_absent_at_end':predicates['Recorded_GPU_PIDs_absent'](rows[-1]),'GPU_PID_scope':'GPU3 exclusive E5a generation; empty initial set means clients had already released their GPU contexts','followup_run':f.get('run_id'),'observed_initial_GPU_PIDs':','.join(sorted(initialpids)),'last_gpu_memory':rows[-1]['gpu_memory'].strip(),'authorization_record_observed':'Reclaim_authorization_record_seen' in found,'completion_record_observed':'Reclaim_completion_record_seen' in found,'event_order_note':'Intervals may overlap; no total event order inferred from simultaneous polls.','max_actual_poll_gap_s':max((b['monotonic_ns']-a['monotonic_ns'])/1e9 for a,b in zip(rows,rows[1:]))})
write('E5a-cells',e5);write('E5a-event-intervals',eventrows)
summary=[]
for mode in ['normal','active']:
 v=[x['elapsed_to_observed_complete_s'] for x in e5 if x['mode']==mode and x['complete'] and x['followup_passed'] and x['recorded_GPU_PIDs_absent_at_end']]
 if v:summary.append({'mode':mode,'n_independent_generations':len(v),'mean_s':statistics.mean(v),'sd_s':statistics.stdev(v) if len(v)>1 else None,'min_s':min(v),'max_s':max(v)})
write('E5a-summary',summary)
print(json.dumps({'E3_cells':len(e3),'E5a_cells':len(e5)}))
