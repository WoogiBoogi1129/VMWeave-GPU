"""Host open-loop request generator. Requests are nested within independent blocks."""
import time,urllib.request,json,pathlib,concurrent.futures,hashlib
from record import ROOT
from stage_bn import old
MODEL=None
BODY=None
def select(model):
 global MODEL,BODY
 MODEL=model;BODY=(old/'raw'/('gpu3-native-model-'+model)/'input.npy').read_bytes()
def request(base,index,scheduled_ns,warm=False):
 t=time.monotonic_ns();row={'request_id':index,'scheduled_ns':scheduled_ns,'start_ns':t,'dispatch_lateness_ns':max(0,t-scheduled_ns),'warmup':warm}
 try:
  req=urllib.request.Request(base+'/predictions/'+MODEL,data=BODY,headers={'Content-Type':'application/octet-stream','X-Thesis-Request':str(index)});resp=urllib.request.urlopen(req,timeout=60);data=resp.read();row.update(status=resp.status,response=json.loads(data))
 except Exception as e:row['error']=str(e)
 row['end_ns']=time.monotonic_ns();row['latency_ns']=row['end_ns']-t;return row

def run(base,out,rate,count,phase):
 out=pathlib.Path(out);out.mkdir(parents=True,exist_ok=False);start=time.monotonic_ns();futures=[]
 with concurrent.futures.ThreadPoolExecutor(max_workers=32) as pool:
  for i in range(count):
   scheduled=start+int(i*1e9/rate);time.sleep(max(0,(scheduled-time.monotonic_ns())/1e9));futures.append(pool.submit(request,base,i,scheduled))
  rows=[f.result() for f in futures]
 (out/'requests.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in rows));(out/'context.json').write_text(json.dumps({'phase':phase,'offered_rate_rps':rate,'offered_requests':count,'max_inflight_threads':32,'request_timeout_s':60,'generator_location':'gpu-4 host','connection_policy':'urllib.request; new HTTP request connections','start_ns':start,'finish_ns':time.monotonic_ns(),'input_sha256':hashlib.sha256(BODY).hexdigest(),'independent_unit':'server/backend generation, not individual request'},indent=2));return rows
