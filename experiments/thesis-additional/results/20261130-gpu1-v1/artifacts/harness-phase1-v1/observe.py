#!/usr/bin/env python3
import argparse,json,pathlib,subprocess,time,datetime
p=argparse.ArgumentParser();p.add_argument('--out',required=True,type=pathlib.Path);p.add_argument('--seconds',type=float,default=600);p.add_argument('--interval',type=float,default=1);p.add_argument('--vm',default='thesis-1130-p-a');a=p.parse_args()
a.out.mkdir(parents=True,exist_ok=False);start=time.monotonic_ns()
def cmd(args):
 t=time.monotonic_ns();r=subprocess.run(args,capture_output=True,text=True,timeout=10)
 return {'start_ns':t,'end_ns':time.monotonic_ns(),'rc':r.returncode,'stdout':r.stdout,'stderr':r.stderr}
with (a.out/'timeline.jsonl').open('w') as f:
 while (time.monotonic_ns()-start)/1e9<a.seconds and not (a.out/'STOP').exists():
  now=time.monotonic_ns();row={'observer_origin_ns':start,'observed_ns':now,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'poll_period_s':a.interval}
  row['gpu']=cmd(['nvidia-smi','-i','GPU-1b4de6a0-88ae-4004-98b9-035906a2473f','--query-gpu=uuid,memory.used,utilization.gpu,clocks.sm,power.draw','--format=csv,noheader,nounits'])
  row['processes']=cmd(['nvidia-smi','-i','GPU-1b4de6a0-88ae-4004-98b9-035906a2473f','--query-compute-apps=pid,process_name,used_gpu_memory','--format=csv,noheader,nounits'])
  row['resources']=cmd(['kubectl','--request-timeout=8s','get','vm,vmi,pods,sharedmemorychannels,channelattachments','-n','vmweave-test-a','-o','json'])
  if row['resources']['rc']==0:
   objects=json.loads(row['resources'].pop('stdout'))['items'];row['resources']['objects']=[x for x in objects if x['metadata']['name'].startswith(a.vm) or x['metadata']['name'].startswith('virt-launcher-'+a.vm+'-')]
  row['sampling_cost_ns']=time.monotonic_ns()-now;f.write(json.dumps(row)+'\n');f.flush();time.sleep(max(0,a.interval-row['sampling_cost_ns']/1e9))
