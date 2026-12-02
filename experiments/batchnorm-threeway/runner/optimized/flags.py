"""Verify the live broker configuration, then prepare the next fresh binding."""
import hashlib,json,shlex,subprocess as sp
from record import ROOT

def check(c, enabled, path):
    expected=str(int(enabled))
    cmd="""set -eu
p=$(pgrep -f '^/usr/bin/python3 /opt/vmweave/control/guest_broker.py ' | head -1)
test -n "$p"
sudo cat /proc/"$p"/environ | tr '\\000' '\\n' | grep -E '^VMWEAVE_(BULK_COPY|KERNEL_BATCH)='
sha256sum /opt/vmweave/control/guest_broker.py /opt/vmweave/lib/libvmweave_guest.so
uname -r"""
    lines=sp.check_output(c['ssh']+[cmd],text=True).splitlines()
    for k in ['VMWEAVE_BULK_COPY','VMWEAVE_KERNEL_BATCH']:
        assert k+'='+expected in lines,lines
    for name in ['guest_broker.py','libvmweave_guest.so']:
        h=hashlib.sha256((ROOT/'build/guest0514'/name).read_bytes()).hexdigest()
        assert any(x.startswith(h+'  ') for x in lines),lines
    path.write_text(json.dumps(dict(live=lines,gpu=c['channel_status']['gpuUUID'],worker=c['worker_uid'],vmi=c['vmi_uid']),indent=2)+'\n')

def prepare_next(c, enabled):
    value=str(int(enabled))
    settings=(ROOT/'build/original-broker.env').read_text()
    for k in ['VMWEAVE_BULK_COPY','VMWEAVE_KERNEL_BATCH']:
        assert k+'=0' in settings.splitlines()
        settings=settings.replace(k+'=0',k+'='+value)
    sp.run(c['ssh']+['sudo tee /etc/vmweave/guest-broker.env >/dev/null && sudo sync'],input=settings,text=True,check=True)
