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
        (dir/(model+'.json')).write_text(json.dumps(boundaries,indent=2)+'\n')
        print(model,boundaries[-1],flush=True)
    with (dir/'profile.bin').open('wb') as fp:
        sp.run(c['ssh']+['sudo cat /tmp/cnn-wire-profile.bin'],stdout=fp,check=True)
finally:
    original=ROOT/'build/guest0514/guest_broker.py'
    with original.open('rb') as f:
        sp.run(c['ssh']+['sudo tee '+broker+'.release >/dev/null && sudo chmod --reference='+broker+' '+broker+'.release && sudo mv '+broker+'.release '+broker],stdin=f,check=True)
    assert sh('sha256sum '+broker).split()[0]==hashlib.sha256(original.read_bytes()).hexdigest()
    sp.run(c['ssh']+['sudo tee /etc/vmweave/guest-broker.env >/dev/null'],input=(ROOT/'build/original-broker.env').read_bytes(),check=True)
    sh('sudo sync')
    halt(ROOT/'raw/qual-stop',name)
