import subprocess,json
from record import ROOT,run
import flyt_lifecycle,extended_nw
assert extended_nw.measure('N')['valid']
c=flyt_lifecycle.start(ROOT/'raw/f-file-module-generation')
try:
 assert extended_nw.measure('F-SHM',c)['valid']
 subprocess.run(c['scp']+[str(ROOT/'scripts/flyt_cudnn_smoke.py'),'ubuntu@'+c['ip']+':/tmp/flyt-test/'],check=True)
 p,rc=run('f-cudnn-original-minimal',c['ssh']+['sudo timeout -k 5 60 env -u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test python3 /tmp/flyt-test/flyt_cudnn_smoke.py'],timeout=80)
 (ROOT/'analysis/f-cudnn-original-minimal.json').write_text(json.dumps({'run_id':p.name,'returncode':rc,'identity':c},indent=2))
 subprocess.run(c['scp']+[str(ROOT/'build/guest'/x) for x in ['flyt-probe-file','sequence-v2.cubin','cuobjdump']]+['ubuntu@'+c['ip']+':/tmp/flyt-test/'],check=True)
 subprocess.run(c['ssh']+['sudo mkdir -p /usr/local/cuda/bin && sudo cp /tmp/flyt-test/cuobjdump /usr/local/cuda/bin/cuobjdump; mkdir -p /tmp/flyt-test/file-qual'],check=True)
 subprocess.run(['kubectl','exec','-n',c['namespace'],'thesis-1130-f-backend','-c','server','--','mkdir','-p','/tmp/flyt-test'],check=True)
 with (ROOT/'build/guest/sequence-v2.cubin').open('rb') as f:subprocess.run(['kubectl','exec','-i','-n',c['namespace'],'thesis-1130-f-backend','-c','server','--','sh','-c','cat > /tmp/flyt-test/sequence-v2.cubin'],stdin=f,check=True)
 p,rc=run('f-file-module-copy-ptx-assembled',c['ssh']+['sudo timeout -k 5 90 env -u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test /tmp/flyt-test/flyt-probe-file /tmp/flyt-test/sequence-v2.cubin /tmp/flyt-test/file-qual 0,2,8 1 0 1'],timeout=110)
 subprocess.run(c['scp']+['ubuntu@'+c['ip']+':/tmp/flyt-test/file-qual/*.u64',str(p)],capture_output=True)
 (ROOT/'analysis/f-module-qualification.json').write_text(json.dumps({'run_id':p.name,'returncode':rc,'passed':rc==0,'scope':'Offline PTX assembled into cubin; cuModuleLoad from identical guest/server pathname. Prior cuModuleLoadData PTX/ELF attempts retained separately.','identity':c},indent=2))
finally:flyt_lifecycle.stop(ROOT/'raw/f-file-module-stop')
