"""Exercise both opt-in paths on the experiment GPU after the service campaign."""
import hashlib
import json
import re
import subprocess as sp
from record import ROOT
from vm_lifecycle import start, halt
from flags import prepare_next

vm='bn-threeway-p'
broker='/opt/vmweave/control/guest_broker.py'
original=ROOT/'build/guest0514/guest_broker.py'
instrumented=ROOT/'build/broker-diagnostic.py'
out=ROOT/'raw/control'
out.mkdir()

def install(c,path):
    with path.open('rb') as f:
        sp.run(c['ssh']+[f'sudo tee {broker}.bn-control >/dev/null && sudo chmod --reference={broker} {broker}.bn-control && sudo mv {broker}.bn-control {broker}'],stdin=f,check=True)
    sha=sp.check_output(c['ssh']+['sha256sum '+broker],text=True).split()[0]
    assert sha==hashlib.sha256(path.read_bytes()).hexdigest()

c=start(ROOT/'raw/control-setup-start',vm)
try:
    install(c,instrumented)
    prepare_next(c,True)
finally:
    halt(ROOT/'raw/control-setup-stop',vm)
c=start(ROOT/'raw/control-start',vm)
dst='/tmp/bn-positive'
env='env VMWEAVE_BULK_DIRECT=0 VMWEAVE_BULK_COPY=1 VMWEAVE_KERNEL_BATCH=1 VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_MIRROR_DEVICE_VA=1 LD_LIBRARY_PATH=/opt/vmweave/lib'
try:
    sp.run(c['ssh']+['mkdir -p '+dst],check=True)
    sp.run(c['scp']+[str(ROOT/'build/guest'/n) for n in ('comm-b-probe','comm-probe','sequence-v2.ptx')]+['ubuntu@'+c['ip']+':'+dst+'/'],check=True)
    rows=[]
    for kind,exe,group,size in [('B','comm-b-probe','P-batch',100),('H2D','comm-probe','P-bulk',1048576),('D2H','comm-probe','P-bulk',1048576)]:
        cmd=f'cd {dst} && mkdir -p {kind} && sudo {env} ./{exe} /opt/vmweave/lib/libvmweave_guest.so {group} {kind} {size} 1 0 {dst}/sequence-v2.ptx {dst}/{kind} 20261201'
        r=sp.run(c['ssh']+[cmd],capture_output=True,text=True,timeout=100)
        (out/(kind+'.txt')).write_text(r.stdout+r.stderr)
        r.check_returncode()
        events=[json.loads(line) for line in r.stdout.splitlines() if line.startswith('{')]
        assert any(x.get('event')=='RESULT' and x['correct'] for x in events)
    trace=sp.check_output(c['ssh']+["sudo journalctl -b -u vmweave-guest-broker.service -o cat --no-pager | grep '^BNPATH '"],text=True)
    (out/'events.txt').write_text(trace)
    events=[tuple(map(int,line.split()[1:])) for line in trace.splitlines()]
    lengths=[n for ns,op,k,n in events if op==0x2035]
    result=dict(batch_packets=len(lengths),batch_records=sum(lengths),largest_packet=max(lengths),h2d_bulk=sum(1 for ns,op,k,n in events if op==0x7ff3 and k==1),d2h_bulk=sum(1 for ns,op,k,n in events if op==0x7ff3 and k==2))
    assert result['largest_packet']>1 and min(result['h2d_bulk'],result['d2h_bulk'])>0,result
    (out/'result.json').write_text(json.dumps(result,indent=2)+'\n')
finally:
    install(c,original)
    prepare_next(c,False)
    assert sp.check_output(c['ssh']+['cat /etc/vmweave/guest-broker.env'],text=True)==(ROOT/'build/original-broker.env').read_text()
    halt(ROOT/'raw/control-stop',vm)
