"""Restore only this experiment's guest Broker source, then halt and release its Worker."""
from pathlib import Path
import subprocess,hashlib,json
from record import ROOT
import vm_lifecycle as p
def restore(prefix='cleanup'):
 out=ROOT/'raw'/prefix;out.mkdir();c=None
 try:
  c=p.start(out/'A','comm-1201-q-a')
  source=ROOT/'build/guest_broker.original.py';h=hashlib.sha256(source.read_bytes()).hexdigest()
  subprocess.run(c['scp']+[str(source),'ubuntu@'+c['ip']+':/tmp/guest_broker.restore.py'],check=True)
  subprocess.run(c['ssh']+['sudo cp /tmp/guest_broker.restore.py /opt/vmweave/control/guest_broker.py && sudo rm -f /tmp/vmw-stage-enabled'],check=True)
  observed=subprocess.check_output(c['ssh']+['sha256sum /opt/vmweave/control/guest_broker.py /opt/vmweave/lib/libvmweave_guest.so'],text=True);assert observed.split()[0]==h
  (ROOT/'environment/broker-restoration.json').write_text(json.dumps({'restored':True,'observed':observed,'expected_original_broker_sha256':h,'note':'Restored source while idle; subsequent halt discards diagnostic process. No service restart or binding guard bypass.'},indent=2))
 finally:p.halt(out/'stop-A','comm-1201-q-a')
if __name__=='__main__':restore()
