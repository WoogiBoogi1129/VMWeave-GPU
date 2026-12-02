from pathlib import Path
import subprocess,json,csv,array,statistics,hashlib,math,re
ROOT=Path(__file__).resolve().parents[1];PY='/home/ubuntu/taeuk/thesis-experiments/20261130-gpu1-v1/build/analysis-venv/bin/python'
OUT=ROOT/'analysis/main';recreated=ROOT/'analysis/recreated'
subprocess.run([PY,str(ROOT/'scripts/analyze_all.py'),'main',str(recreated)],check=True)
checks={p.name:hashlib.sha256(p.read_bytes()).hexdigest()==hashlib.sha256((recreated/p.name).read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file()};assert all(checks.values()),checks
rows=list(csv.DictReader((OUT/'blocks.csv').open()));assert len(rows)==120
sync_blocks=list(csv.DictReader((OUT/'worker-sync-blocks.csv').open()));assert len(sync_blocks)==40 and all(int(r['calls'])==16 for r in sync_blocks)
lookup={};starts={};profile_copies=0
for r in rows:
 p=ROOT/r['raw'];a=array.array('Q');a.frombytes((p/'complete.u64').read_bytes());assert len(a)==16
 assert math.isclose(statistics.median(a)/1e6,float(r['end_to_end_ms']),rel_tol=1e-12)
 assert math.isclose(statistics.mean(a)/1e6,float(r['end_to_end_mean_ms']),rel_tol=1e-12)
 assert math.isclose(len(a)*67108864/sum(a)*1e9/2**30,float(r['throughput_GiB_s']),rel_tol=1e-12)
 lookup[(r['block'],r['group'],r['direction'],r['mode'])]=statistics.median(a)
 meta=json.loads((p/'result.json').read_text());run=ROOT/'raw'/meta['run_id'];starts[(r['block'],r['group'],r['direction'],r['mode'])]=json.loads((run/'run.json').read_text())['start_monotonic_ns']
 if r['group']=='F-SHM':assert re.findall(r'proc_be_off from cmgr: (-?\d+)',(run/'stdout.txt').read_text())==['0']
 else:
  env=next(e for e in meta['events'] if e['event']=='PATH_STATE');assert env['P_batch_env']=='0' and env['P_bulk_env']==str(int(r['group']=='P-bulk'));assert (env['memfd_mappings']>0)==(r['group']=='P-bulk')
 if r['mode']!='profile':continue
 d=json.loads((p/'result.json').read_text());event=next(e for e in d['events'] if e['event']=='RESULT');warm=event['warmup_operations'];direction=1 if r['direction']=='H2D' else 2;chunks=1 if r['group']=='F-SHM' else 4
 copies=[]
 for line in (ROOT/'trace-jobs'/(p.name+'.job.out')).read_text().splitlines():
  t=line.split(',')
  if t[0]=='COPY' and int(t[3])==direction:copies.append(tuple(map(int,t[1:])))
 copies.sort(key=lambda x:x[4]);start=(warm+(direction==1))*chunks;copies=copies[start:start+len(a)*chunks]
 assert len(copies)==len(a)*chunks and all(c[3]==67108864//chunks and c[6]==0 for c in copies)
 ms=sum(c[5]-c[4] for c in copies)/len(a)/1e6;assert math.isclose(ms,float(r['worker_cuda_ms']),rel_tol=1e-12)
 if chunks==4:
  clients=[{k:int(v) for k,v in x.items()} for x in csv.DictReader((p/'client.csv').open())];brokers=json.loads(next(p.glob('vmw-stage-broker-*.json')).read_text());pairs=[(c,b) for c,b in zip(clients,brokers) if c['direction']==direction][start:start+len(a)*chunks]
  for key,ns in [('request_handoff_ms',sum(b['received_ns']-c['send_ns'] for c,b in pairs)),('response_return_ms',sum(c['end_ns']-b['ready_ns'] for c,b in pairs)),('broker_native_ms',sum(b['native_end_ns']-b['native_start_ns'] for c,b in pairs))]:assert math.isclose(ns/len(a)/1e6,float(r[key]),rel_tol=1e-12)
  sync=[]
  for line in (ROOT/'trace-jobs'/(p.name+'.job.out')).read_text().splitlines():
   t=line.split(',')
   if t[0]=='SYNC':sync.append(tuple(map(int,t[1:])))
  elapsed=[]
  for i in range(len(a)):
   last=copies[4*i+3];s=min((x for x in sync if x[0]==last[0] and x[4]>=last[5]),key=lambda x:x[4]);assert s[6]==0;elapsed.append(s[5]-s[4])
  sr=next(x for x in sync_blocks if (x['block'],x['group'],x['direction'])==(r['block'],r['group'],r['direction']));assert math.isclose(statistics.mean(elapsed)/1e6,float(sr['worker_final_sync_mean_ms']),rel_tol=1e-12)
 profile_copies+=len(a)
pairrows=list(csv.DictReader((OUT/'overhead-blocks.csv').open()));assert len(pairrows)==60
for g in ['F-SHM','P0','P-bulk']:
 for d in ['H2D','D2H']:assert sum(starts[str(b),g,d,'baseline']<starts[str(b),g,d,'profile'] for b in range(1,11))==5,(g,d)
for r in pairrows:
 key=(r['block'],r['group'],r['direction']);assert math.isclose(lookup[(*key,'profile')]/lookup[(*key,'baseline')],float(r['profile_over_baseline']),rel_tol=1e-12)
protocol=json.loads((ROOT/'protocol.json').read_text());assert (ROOT/'protocol.json').read_bytes()==(ROOT/'artifacts/main-frozen-protocol.json').read_bytes()
for n,h in protocol['hashes'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h,n
libraries=json.loads((ROOT/'environment/probed-library-hashes.json').read_text());assert set(libraries)=={'F-SHM','P0','P-bulk'}
manifest=json.loads((ROOT/'environment/manifest.json').read_text());expected_cuda=manifest['parent_files']['build/cuda-libs/libcudart.so.12']
for g,v in libraries.items():
 assert v['library_sha256']==expected_cuda
 assert v['executable_sha256']==(manifest['FLYT_source']['selected_server_sha256'] if g=='F-SHM' else manifest['worker_image_provenance']['observed_session_worker_sha256'])
parent=Path(json.loads((ROOT/'environment/parent.json').read_text())['source']);subprocess.run(['sha256sum','-c','SHA256SUMS','--quiet'],cwd=parent,check=True)
(ROOT/'analysis/independent-audit.json').write_text(json.dumps({'status':'PASS','cells':len(rows),'profile_copies_recomputed':profile_copies,'paired_overhead_ratios':len(pairrows),'recreated_artifact_hash_equality':checks,'frozen_measurement_hashes_unchanged':True,'parent_result_checksums_unchanged':True,'independent_checks':'stdlib array/statistics; Worker CSV direct duration sums; Guest request/response/native spans; original u64 medians/means/throughput; paired overhead ratios'},indent=2))
print('PASS independent arithmetic, frozen runtime/measurement hashes and byte-identical regenerated artifacts')
