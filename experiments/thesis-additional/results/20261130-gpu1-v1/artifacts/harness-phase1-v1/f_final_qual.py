import json,subprocess
from record import ROOT,run
import flyt_lifecycle,measure_e1
s=json.loads((ROOT/'build/flyt-state.json').read_text())
# All generated model records have been fetched. Reclaim staging from this owned VM.
run('f-owned-model-staging-reclaim',s['ssh']+['sudo rm -rf /opt/thesis-campaign /opt/torch-venv /opt/flyt-cuda-libs; sudo fstrim -v /'],timeout=90)
flyt_lifecycle.stop(ROOT/'raw/f-compat-models-stop')
s=flyt_lifecycle.start(ROOT/'raw/f-final-qualification-generation')
subprocess.run(s['scp']+[str(ROOT/'build/guest'/x) for x in ['flyt-probe','sequence-v2.cubin']]+[str(ROOT/'scripts/guest_sgemm.py'),str(ROOT/'scripts/flyt_quota_probe.py'),'ubuntu@'+s['ip']+':/tmp/flyt-test/'],check=True)
run('f-final-cubin-copy',s['ssh']+['mkdir -p /tmp/flyt-test/cubin-qual; sudo timeout -k 5 90 env -u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test /tmp/flyt-test/flyt-probe /tmp/flyt-test/sequence-v2.cubin /tmp/flyt-test/cubin-qual 0,2,8 1 0 1'],timeout=110)
run('f-final-sgemm',s['ssh']+['sudo timeout -k 5 60 env -u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test SMOKE_INTERCEPTOR=/tmp/flyt-test/cricket-client.so GROUP=F-SHM python3 /tmp/flyt-test/guest_sgemm.py'],timeout=80)
run('f-final-quota-enforcement',s['ssh']+['sudo timeout -k 5 90 env -u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test python3 /tmp/flyt-test/flyt_quota_probe.py'],timeout=110)
results=measure_e1.measure('F-SHM',0,'compat-qualification',s)
assert all(x['valid'] for x in results),'F Rodinia correctness failed; preserve and diagnose'
flyt_lifecycle.stop(ROOT/'raw/f-final-qualification-stop')
print('FINAL_F_RODINIA_QUALIFICATION_PASSED',flush=True)
