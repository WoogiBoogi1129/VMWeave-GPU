import collections,hashlib,json,shlex,subprocess as sp
from pathlib import Path
from record import ROOT
from stage_bn import old,remote
from vm_lifecycle import start,halt
from campaign_bn import MODELS,stage_store

dir=ROOT/'raw/qualification';dir.mkdir()
name='bn-threeway-p'
c=start(ROOT/'raw/qual-start',name)
def sh(cmd):return sp.check_output(c['ssh']+[cmd],text=True)
def upload(src,dest):sp.run(c['scp']+[str(src),'ubuntu@'+c['ip']+':'+dest],check=True)
broker='/opt/vmweave/control/guest_broker.py'
try:
    stage_store(c)
    digest=sh('sha256sum '+broker).split()[0]
    assert digest==hashlib.sha256((ROOT/'build/broker-diagnostic.py').read_bytes()).hexdigest()
    guest=remote+'/opt-probe';sh('mkdir -p '+guest)
    upload(ROOT/'scripts/probe_handler.py',guest+'/probe.py')
    env=f'env VMWEAVE_STATE_CACHE=0 VMWEAVE_BULK_COPY=1 VMWEAVE_KERNEL_BATCH=1 VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_MIRROR_DEVICE_VA=1 LD_PRELOAD=/opt/vmweave/lib/libvmweave_guest.so LD_LIBRARY_PATH=/opt/vmweave/lib:{remote}/build/model-extra/cudnn:{remote}/flyt-cuda-libs PYTHONPATH={remote}/build/service-extra/python VISION_ROOT={remote}/build/service-extra/python/torchvision TORCH_CUDNN_V8_API_DISABLED=1 DISABLE_ADDMM_CUDA_LT=1'
    for model in MODELS:
        for n in ['input.npy','cpu.npy']:
            upload(old/'raw'/('gpu3-native-model-'+model)/n,guest+'/'+n)
        cmd=f'cd {guest} && sudo {env} {remote}/torch-venv/bin/python probe.py {model} {remote} input.npy cpu.npy'
        r=sp.run(c['ssh']+[cmd],capture_output=True,text=True,timeout=420)
        (dir/(model+'.log')).write_text(r.stdout+r.stderr)
        r.check_returncode()
        boundaries=json.loads(next(x[9:] for x in r.stdout.splitlines() if x.startswith('BNRESULT ')))
        timeline=sh("sudo journalctl -b -u vmweave-guest-broker.service -o cat --no-pager | grep '^BNPATH '")
        events=[tuple(map(int,line.split()[1:])) for line in timeline.splitlines()]
        for phase in boundaries:
            rows=[(api,kind,n) for ns,api,kind,n in events if phase['begin']<=ns<=phase['end']]
            phase['counts']=dict(collections.Counter(hex(api) for api,k,n in rows))
            phase['batch_records']=sum(n for api,k,n in rows if api==0x2035)
            phase['bulk_payload_bytes']={str(direction):sum(n for api,k,n in rows if api==0x7ff3 and k==direction) for direction in (1,2)}
            phase['bulk_copies']={str(direction):sum(1 for api,k,n in rows if api==0x7ff3 and k==direction) for direction in (1,2)}
        (dir/(model+'.json')).write_text(json.dumps(boundaries,indent=2)+'\n')
        print(model,boundaries[-1],flush=True)
    (dir/'events.txt').write_text(timeline)
finally:
    original=ROOT/'build/guest0514/guest_broker.py'
    with original.open('rb') as f:
        sp.run(c['ssh']+['sudo tee '+broker+'.release >/dev/null && sudo chmod --reference='+broker+' '+broker+'.release && sudo mv '+broker+'.release '+broker],stdin=f,check=True)
    assert sh('sha256sum '+broker).split()[0]==hashlib.sha256(original.read_bytes()).hexdigest()
    sh('sudo sync')
    halt(ROOT/'raw/qual-stop',name)
