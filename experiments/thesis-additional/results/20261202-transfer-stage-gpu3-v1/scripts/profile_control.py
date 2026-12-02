from pathlib import Path
import subprocess,json,time,hashlib
from record import ROOT
def broker_mode(c,enabled):
 ssh=c['ssh'];folder='/tmp/thesis-stage'
 subprocess.run(ssh+['mkdir -p '+folder],check=True)
 for name in ['guest_broker.original.py','guest_broker.profile.py']:
  subprocess.run(c['scp']+[str(ROOT/'build'/name),'ubuntu@'+c['ip']+':'+folder+'/'+name],check=True)
 subprocess.run(c['scp']+[str(ROOT/'build/guest/client-stage.so'),'ubuntu@'+c['ip']+':/tmp/thesis-guest/'],check=True)
 path='/opt/vmweave/control/guest_broker.py';actual=subprocess.check_output(ssh+['sha256sum '+path],text=True).split()[0]
 name='guest_broker.profile.py'
 assert actual==hashlib.sha256((ROOT/'build'/name).read_bytes()).hexdigest(),actual
 subprocess.run(ssh+['sudo touch /tmp/vmw-stage-enabled' if enabled else 'sudo rm -f /tmp/vmw-stage-enabled'],check=True)
 subprocess.run(ssh+['sudo rm -f /tmp/vmw-stage-broker-*.json'],check=True)
 return {'enabled':enabled,'broker_sha256':hashlib.sha256((ROOT/'build'/name).read_bytes()).hexdigest()}
def start_trace(c,group,name,pod_uid=None):
 p=ROOT/'trace-jobs'/(name+'.job.json');assert not p.exists()
 p.write_text(json.dumps({'pod_uid':pod_uid or c['worker_uid'],'group':group}))
 for _ in range(300):
  if p.with_suffix('.failure.json').exists():raise RuntimeError(p.with_suffix('.failure.json').read_text())
  if p.with_suffix('.ready.json').exists():return p
  time.sleep(.1)
 raise TimeoutError('Root collector did not acknowledge')
def stop_trace(p):
 p.with_suffix('.stop').touch()
 for _ in range(300):
  if p.with_suffix('.done.json').exists():
   d=json.loads(p.with_suffix('.done.json').read_text());assert d['returncode']==0,d;return
  time.sleep(.1)
 raise TimeoutError('Root collector stop')
