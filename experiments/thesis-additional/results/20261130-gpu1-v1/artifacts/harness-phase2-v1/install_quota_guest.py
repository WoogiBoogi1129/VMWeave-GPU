from record import ROOT
from vm_lifecycle import start
import subprocess,json,sys,pathlib
name=sys.argv[1];c=start(ROOT/'raw'/('qual-start-'+name),name,bootstrap=True)
subprocess.run(c['scp']+['-r',str(ROOT/'build/guest'),'ubuntu@'+c['ip']+':/tmp/thesis-guest'],check=True)
subprocess.run(c['ssh']+['sudo sh /tmp/thesis-guest/install_guest_broker.sh /tmp/thesis-guest && sudo systemctl restart vmweave-guest-broker.service'],check=True)
# Late-added diagnostic files are not installed by the runtime manifest, but run from /tmp.
subprocess.run(c['scp']+[str(ROOT/'build/cuda-libs'/n) for n in ['libcudart.so.12','libcublas.so.12','libcublasLt.so.12']]+['ubuntu@'+c['ip']+':/tmp/thesis-guest/'],check=True)
(ROOT/'build'/('connection-'+name+'.json')).write_text(json.dumps(c,indent=2));print(name,'ready')
