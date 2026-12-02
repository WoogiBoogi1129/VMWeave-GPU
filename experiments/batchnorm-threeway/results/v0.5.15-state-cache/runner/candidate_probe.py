from pathlib import Path
import hashlib,json,subprocess as sp
from record import ROOT
from vm_lifecycle import start,halt
from flags import check
from stage_bn import remote,old
from campaign_bn import MODELS
out=ROOT/'raw/candidate-probe'
out.mkdir()
c=start(ROOT/'raw/candidate-start','bn-threeway-p')
try:
    check(c,True,out/'flags.json')
    probe=(ROOT/'scripts/probe_handler.py').read_text().replace("    for phase in ['warmup','inference']:", """    import ctypes
    lib=ctypes.CDLL(None)
    def counters():
        raw=(ctypes.c_uint64*6)()
        lib.vmweave_broker_cache_stats(raw)
        return list(raw)
    for phase in ['warmup','inference','repeat']:
        before=counters()""").replace("results.append(dict(phase=phase,begin=begin,end=end,max_abs_error=", "results.append(dict(phase=phase,begin=begin,end=end,before=before,after=counters(),max_abs_error=")
    (out/'probe.py').write_text(probe)
    dst=remote+'/candidate-auto'
    def put(path,name):
        sp.run(c['scp']+[str(path),'ubuntu@'+c['ip']+':'+dst+'/'+name],check=True)
    put(out/'probe.py','probe.py')
    for k,m in enumerate(MODELS):
        for name in ['input.npy','cpu.npy']:put(old/'raw'/('gpu3-native-model-'+m)/name,name)
        for group in (['release','candidate'] if k!=1 else ['candidate','release']):
            lib=('/opt/vmweave/lib' if group=='release' else dst)
            env=f'env -u VMWEAVE_STATE_CACHE -u FLYT_STATE_CACHE VMWEAVE_BULK_COPY=1 VMWEAVE_KERNEL_BATCH=1 VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_MIRROR_DEVICE_VA=1 LD_PRELOAD={lib}/libvmweave_guest.so LD_LIBRARY_PATH={lib}:{remote}/build/model-extra/cudnn:{remote}/flyt-cuda-libs PYTHONPATH={remote}/build/service-extra/python VISION_ROOT={remote}/build/service-extra/python/torchvision TORCH_CUDNN_V8_API_DISABLED=1 DISABLE_ADDMM_CUDA_LT=1'
            cmd=f'cd {dst} && sudo {env} {remote}/torch-venv/bin/python probe.py {m} {remote} input.npy cpu.npy'
            r=sp.run(c['ssh']+[cmd],capture_output=True,text=True,timeout=400)
            stem=group+'-'+m
            (out/(stem+'.log')).write_text(r.stdout+r.stderr)
            r.check_returncode()
            result=json.loads(next(x[9:] for x in r.stdout.splitlines() if x.startswith('BNRESULT ')))
            (out/(stem+'.json')).write_text(json.dumps(result,indent=2))
            assert all(r['after'][0]==int(group=='candidate') for r in result[1:])
            print(group,m,[round((x['end']-x['begin'])/1e6,1) for x in result[1:]],result[-1]['after'],flush=True)
finally:
    halt(ROOT/'raw/candidate-stop','bn-threeway-p')
