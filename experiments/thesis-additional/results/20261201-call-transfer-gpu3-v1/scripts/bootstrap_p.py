import pathlib,subprocess,json
from record import ROOT
from vm_lifecycle import start,halt
from stage_generation import stage
for name in ['comm-1201-q-a','comm-1201-q-b']:
 c=start(ROOT/'raw'/('bootstrap-'+name),name,bootstrap=True)
 subprocess.run(c['scp']+['-r',str(ROOT/'build/guest'),'ubuntu@'+c['ip']+':/tmp/thesis-guest'],check=True)
 # Own fresh VM only: stop any inherited broker before replacing its files; never reopen its live transport.
 subprocess.run(c['ssh']+['sudo systemctl stop vmweave-guest-broker.service 2>/dev/null || true; sudo sh /tmp/thesis-guest/install_guest_broker.sh /tmp/thesis-guest'],check=True)
 env='VMWEAVE_BULK_COPY=1\nVMWEAVE_KERNEL_BATCH=0\nVMWEAVE_TRACE_REQUESTS=0\nVMWEAVE_METRICS=0\n'
 subprocess.run(c['ssh']+['sudo tee /etc/vmweave/guest-broker.env >/dev/null'],input=env,text=True,check=True)
 stage(c)
 (ROOT/'raw'/('bootstrap-'+name)/'guest-environment.txt').write_text(subprocess.check_output(c['ssh']+['uname -a; lscpu; free -b; cat /etc/os-release; cat /etc/vmweave/guest-broker.env; sha256sum /opt/vmweave/lib/libvmweave_guest.so'],text=True))
 halt(ROOT/'raw'/('bootstrap-stop-'+name),name)
 print(name,'installed and halted for fresh boot',flush=True)
