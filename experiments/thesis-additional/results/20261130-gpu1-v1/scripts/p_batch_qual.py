import json,subprocess
from record import ROOT,run
c=json.loads((ROOT/'build/connection.json').read_text());subprocess.run(c['scp']+[str(ROOT/'build/guest'/x) for x in ['batch-probe-v2','sequence-v2.ptx']]+[str(ROOT/'scripts/guest_sgemm.py'),'ubuntu@'+c['ip']+':/tmp/thesis-guest/'],check=True)
env='env VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_MIRROR_DEVICE_VA=1 LD_PRELOAD=/opt/vmweave/lib/libvmweave_guest.so LD_LIBRARY_PATH=/opt/vmweave/lib:/tmp/thesis-rodinia '
run('p0-sgemm',c['ssh']+['sudo timeout 60 '+env+'SMOKE_INTERCEPTOR=/opt/vmweave/lib/libvmweave_guest.so GROUP=P0 python3 /tmp/thesis-guest/guest_sgemm.py'],timeout=80)
for batch in [0,1]:
 remote='/tmp/thesis-guest/batch-qual-'+str(batch);out=ROOT/'raw'/('batch-qualification-P'+str(batch));out.mkdir()
 p,rc=run('p'+str(batch)+'-batch-qualification',c['ssh']+['mkdir -p '+remote+'; sudo timeout -k 5 180 '+env+'VMWEAVE_KERNEL_BATCH='+str(batch)+' /tmp/thesis-guest/batch-probe-v2 /tmp/thesis-guest/sequence-v2.ptx '+remote+' 0,13,14,15 1 0 1'],timeout=200)
 subprocess.run(c['scp']+['ubuntu@'+c['ip']+':'+remote+'/*.u64',str(out)],check=False)
 (out/'context.json').write_text(json.dumps({'command_run_id':p.name,'returncode':rc,'phase':'qualification','identity':c},indent=2))
