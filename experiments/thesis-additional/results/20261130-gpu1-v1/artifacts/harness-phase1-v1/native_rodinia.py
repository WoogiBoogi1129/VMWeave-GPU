import os,sys,json,pathlib,hashlib,subprocess
from record import ROOT,run
cases={'nw':['2048','10'],'lu':['-s','2064'],'srad':['2048','2048','0','127','0','127','0.5','2'],'sc':['10','20','256','65536','65536','1000','none','output.txt','1']}
for name,args in cases.items():
 out=ROOT/'raw'/('gpu3-native-qualification-'+name);out.mkdir(exist_ok=False)
 cmd=['env','-u','LD_PRELOAD','CUDA_VISIBLE_DEVICES=GPU-1b4de6a0-88ae-4004-98b9-035906a2473f','EXPERIMENT_REPEATS=1','LD_LIBRARY_PATH='+str(ROOT/'build/cuda-libs'),str(ROOT/'build/rodinia'/name),*args]
 p,rc=run('native-rodinia-'+name,cmd,cwd=out,timeout=600)
 rows=[json.loads(s.split('EXPERIMENT_SAMPLE ',1)[1]) for s in (p/'stdout.txt').read_text().splitlines() if s.startswith('EXPERIMENT_SAMPLE ')]
 result={'group':'N','phase':'qualification','not_formal_sample':True,'command_run_id':p.name,'workload':name,'args':args,'returncode':rc,'samples':rows,'correctness':'pending_independent_validation','binary_sha256':hashlib.sha256((ROOT/'build/rodinia'/name).read_bytes()).hexdigest(),'outputs':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.glob('output-*.bin')}}
 (out/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps({'workload':name,'rc':rc,'outputs':len(result['outputs'])}),flush=True)
