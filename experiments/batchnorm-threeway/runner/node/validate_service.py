import pathlib,json,sys,numpy as np
R=pathlib.Path(__file__).resolve().parents[1];out=pathlib.Path(sys.argv[1]);model=json.loads((out/'context.json').read_text())['model'];reference=np.load(R.parent/'20261130-gpu1-v1/raw'/('gpu3-native-model-'+model)/'cpu.npy').reshape(-1);cells=[]
for folder in sorted(out.glob('load-*')):
 rows=[json.loads(x) for x in (folder/'requests.jsonl').read_text().splitlines()];good=[];incorrect=[];fail=[];maximum=0
 for x in rows:
  if x.get('status')!=200:fail.append(x['request_id']);continue
  try:
   y=x['response'];a=np.asarray(y['logits']);error=float(np.abs(a-reference).max());maximum=max(maximum,error);okay=y['model']==model and y['device']=='cuda:0' and a.shape==(1000,) and bool(np.allclose(a,reference,atol=1e-4,rtol=1e-4))
  except Exception:okay=False
  if okay:good.append(x)
  else:incorrect.append(x['request_id'])
 span=(max(x['end_ns'] for x in rows)-min(x['start_ns'] for x in rows))/1e9;lat=[x['latency_ns']/1e6 for x in good];context=json.loads((folder/'context.json').read_text())
 cell={'load_rps':context['offered_rate_rps'],'requests':len(rows),'success_correct':len(good),'transport_errors':len(fail),'incorrect_outputs':len(incorrect),'error_request_ids':fail,'incorrect_request_ids':incorrect,'valid_accuracy':len(good)==len(rows) and not incorrect,'completion_span_s':span,'success_throughput_rps':len(good)/span,'latency_mean_ms':float(np.mean(lat)) if lat else None,'latency_p95_ms':float(np.quantile(lat,.95,method='linear')) if lat else None,'latency_p99_ms':float(np.quantile(lat,.99,method='linear')) if lat else None,'quantile_method':'numpy linear; within-block successful requests, not independent samples','max_absolute_output_error':maximum,'dispatch_lateness_max_ms':max(x['dispatch_lateness_ns'] for x in rows)/1e6};cells.append(cell);(folder/'validation.json').write_text(json.dumps(cell,indent=2))
context=json.loads((out/'context.json').read_text());result={'experiment':'E2','group':context['group'],'block':context['block'],'stage':context['stage'],'cells':cells,'valid':len(cells)==2 and all(x['valid_accuracy'] for x in cells)};(out/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps(result));raise SystemExit(0 if result['valid'] else 1)
