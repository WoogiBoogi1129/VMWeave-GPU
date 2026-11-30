import json,subprocess,shlex
from record import ROOT,run
from measure_e1 import GPU,ENV
from compress_outputs import compress

def measure(group,c=None,suffix=''):
 out=ROOT/'raw'/('qualification-warmup-tail-'+group+suffix);out.mkdir()
 if group=='N':
  command=['taskset','-c','32-39','env','-u','LD_PRELOAD','CUDA_VISIBLE_DEVICES='+GPU,'EXPERIMENT_REPEATS=5','LD_LIBRARY_PATH='+str(ROOT/'build/cuda-libs'),str(ROOT/'build/rodinia/nw'),'2048','10'];p,rc=run(out.name,command,cwd=out,timeout=120)
 else:
  folder='/tmp/thesis-rodinia' if group=='P0' else '/tmp/flyt-test';remote=folder+'/'+out.name;env=ENV if group=='P0' else '-u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test';command=c['ssh']+['mkdir -p '+remote+' && cd '+remote+' && sudo timeout -k 5 120 env '+env+' EXPERIMENT_REPEATS=5 '+folder+'/nw 2048 10'];p,rc=run(out.name,command,timeout=150);subprocess.run(c['scp']+['ubuntu@'+c['ip']+':'+remote+'/output-*.bin',str(out)],check=True)
 rows=[json.loads(x.split('EXPERIMENT_SAMPLE ',1)[1]) for x in (p/'stdout.txt').read_text().splitlines() if x.startswith('EXPERIMENT_SAMPLE ')]
 v=subprocess.run([str(ROOT/'build/analysis-venv/bin/python'),str(ROOT/'scripts/validate_outputs.py'),str(out),'nw','7'],capture_output=True,text=True,timeout=60)
 result={'group':group,'experiment':'warmup qualification','not_formal':True,'samples':rows,'valid':rc==0 and v.returncode==0 and len(rows)==7,'command_run_id':p.name,'validation_rc':v.returncode,'validation_stderr':v.stderr,'identity':c};(out/'result.json').write_text(json.dumps(result,indent=2));compress(out);print(json.dumps(result),flush=True);return result
