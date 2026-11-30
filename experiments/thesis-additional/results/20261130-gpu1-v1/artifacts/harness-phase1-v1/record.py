#!/usr/bin/env python3
"""Record an explicitly provided command, exit status and immutable per-run logs."""
import argparse,datetime,json,os,pathlib,subprocess,time,uuid
ROOT=pathlib.Path(__file__).resolve().parents[1]
def run(name,cmd,cwd=None,timeout=300):
 rid=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'-'+name+'-'+uuid.uuid4().hex[:6]
 p=ROOT/'raw'/rid;p.mkdir(parents=True)
 start=datetime.datetime.now(datetime.timezone.utc).isoformat(); t=time.monotonic_ns(); err=None
 (p/'run.json').write_text(json.dumps({'run_id':rid,'status':'running','command':cmd,'cwd':str(cwd or pathlib.Path.cwd()),'start_utc':start,'start_monotonic_ns':t,'gpu_uuid':'GPU-1b4de6a0-88ae-4004-98b9-035906a2473f'},indent=2)+'\n')
 with (p/'stdout.txt').open('w') as out,(p/'stderr.txt').open('w') as e:
  try:r=subprocess.run(cmd,cwd=cwd,stdout=out,stderr=e,timeout=timeout);rc=r.returncode
  except subprocess.TimeoutExpired:rc=124;err='timeout'
  except OSError as exc:rc=127;err=str(exc)
 meta={'run_id':rid,'status':'finished','start_monotonic_ns':t,'stage':('pilot' if name.startswith('pilot') else 'main_measurement' if name.startswith('main') else 'preparation'),'command':cmd,'cwd':str(cwd or pathlib.Path.cwd()),'start_utc':start,'end_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'duration_ns':time.monotonic_ns()-t,'returncode':rc,'error':err,'gpu_uuid':'GPU-1b4de6a0-88ae-4004-98b9-035906a2473f','gpu_use_authorized':True,'retry_of':None}
 (p/'run.json').write_text(json.dumps(meta,indent=2)+'\n');print(json.dumps({'run_id':rid,'returncode':rc,'path':str(p)}),flush=True);return p,rc
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--name',required=True);a.add_argument('--cwd');a.add_argument('--timeout',type=int,default=300);a.add_argument('cmd',nargs=argparse.REMAINDER);v=a.parse_args();p,rc=run(v.name,v.cmd,v.cwd,v.timeout);raise SystemExit(rc)
