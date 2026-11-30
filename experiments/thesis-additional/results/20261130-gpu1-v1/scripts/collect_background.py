"""Read existing infrastructure history; does not start a new sampling agent."""
import pathlib,json,urllib.request,urllib.parse,datetime,uuid,csv
R=pathlib.Path(__file__).resolve().parents[1];base='http://10.103.23.115:9090';instance='192.168.24.21:9100'
runfile=sorted((R/'raw').glob('*-main-sequential-phase1-e3-*/run.json'))[0];start=datetime.datetime.fromisoformat(json.loads(runfile.read_text())['start_utc']).timestamp();end=datetime.datetime.now(datetime.timezone.utc).timestamp()
out=R/'raw'/('background-existing-prometheus-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+uuid.uuid4().hex[:6]);out.mkdir();queries={
'node_load1':f'node_load1{{instance="{instance}"}}',
'node_load1_scrape_timestamp':f'timestamp(node_load1{{instance="{instance}"}})',
'node_load5':f'node_load5{{instance="{instance}"}}',
'memory_available_bytes':f'node_memory_MemAvailable_bytes{{instance="{instance}"}}',
'cpu_nonidle_fraction_1m':f'1-avg(rate(node_cpu_seconds_total{{instance="{instance}",mode="idle"}}[1m]))',
'native_affinity_cpu_nonidle_fraction_1m':f'1-avg(rate(node_cpu_seconds_total{{instance="{instance}",mode="idle",cpu=~"32|33|34|35|36|37|38|39"}}[1m]))',
'cpu_iowait_fraction_1m':f'avg(rate(node_cpu_seconds_total{{instance="{instance}",mode="iowait"}}[1m]))',
'root_available_bytes':f'node_filesystem_avail_bytes{{instance="{instance}",mountpoint="/"}}',
'node_exporter_up':f'up{{instance="{instance}"}}'}
rows=[];status={}
for name,query in queries.items():
 params={'query':query,'start':start,'end':end,'step':30}
 try:
  x=json.load(urllib.request.urlopen(base+'/api/v1/query_range?'+urllib.parse.urlencode(params),timeout=30));(out/(name+'.json')).write_text(json.dumps({'request':params,'response':x},indent=2));result=x.get('data',{}).get('result',[]);status[name]={'status':x['status'],'series':len(result)}
  for series in result:
   for t,value in series['values']:rows.append({'metric':name,'unix_seconds':t,'value':value,'labels':json.dumps(series['metric'],sort_keys=True),'source_file':str((out/(name+'.json')).relative_to(R))})
 except Exception as exc:status[name]={'error':str(exc)}
metadata={'source':base,'instance':instance,'node':'gpu-4','identity_evidence':'analysis/background-history-availability.json and analysis/background-node-identity.json','start_unix':start,'end_unix':end,'query_step_s':30,'status':status,'scope':'Existing infrastructure monitoring, retrieved after main began. Aggregate host load includes own experiment and other jobs; not a causal perturbation estimate. Prometheus evaluation timestamps can repeat last scrape values; explicit scrape timestamp series retained. CPU rates are1min averages. Not used to exclude samples, adjust conditions or subtract lifecycle clocks.'};(out/'context.json').write_text(json.dumps(metadata,indent=2));(R/'analysis/background-source.json').write_text(json.dumps(metadata,indent=2));f=(R/'analysis/background-timeseries.csv').open('w',newline='');w=csv.DictWriter(f,['metric','unix_seconds','value','labels','source_file']);w.writeheader();w.writerows(rows);f.close();print(json.dumps({'folder':str(out),'samples':len(rows),'status':status}))
