"""Read only the two VMWeave variables from one live TorchServe worker per generation."""
import json
import shlex
import subprocess
import time
from record import ROOT

spec=json.loads((ROOT/'opt-protocol.json').read_text())
code="""from pathlib import Path
import json
for p in Path('/proc').glob('[0-9]*'):
    try:
        cmd=(p/'cmdline').read_bytes().split(b'\\0')
        if not any(x.endswith(b'/ts/model_service_worker.py') for x in cmd):
            continue
        flags={}
        for x in (p/'environ').read_bytes().split(b'\\0'):
            k,_,v=x.partition(b'=')
            if k in (b'VMWEAVE_BULK_COPY',b'VMWEAVE_KERNEL_BATCH'):
                flags[k.decode()]=v.decode()
        print(json.dumps(flags))
    except (FileNotFoundError,ProcessLookupError):
        pass
"""
for b,groups in enumerate(spec['group_orders']):
    for group in groups:
        if group=='F-SHM':
            continue
        stem=f'opt-b{b:02d}-{group}'
        marker=ROOT/'raw'/(stem+'-start')/'identity.json'
        while not marker.exists():time.sleep(5)
        c=json.loads(marker.read_text())
        for _ in range(120):
            read=subprocess.run(c['ssh']+['sudo python3 -c '+shlex.quote(code)],capture_output=True,text=True,timeout=12)
            if read.returncode==0 and read.stdout.strip():
                obs=json.loads(read.stdout.strip())
                val=str(int(group=='Opt'))
                assert obs==dict(VMWEAVE_BULK_COPY=val,VMWEAVE_KERNEL_BATCH=val),obs
                (ROOT/'raw'/(stem+'-app.json')).write_text(json.dumps(dict(group=group,block=b,vmi=c['vmi_uid'],observed=obs),indent=2)+'\n')
                break
            time.sleep(3)
        else:raise RuntimeError(stem+' worker not observed')
