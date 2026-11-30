import os,sys,json,pathlib,hashlib,subprocess,shlex
from record import ROOT,run
cases={'nw':['2048','10'],'lu':['-s','2064'],'srad':['2048','2048','0','127','0','127','0.5','2'],'sc':['10','20','256','65536','65536','1000','none','output.txt','1']}
c=json.loads((ROOT/'build/connection.json').read_text())
for name,args in cases.items():
 out=ROOT/'raw'/('p0-qualification-'+name);out.mkdir(exist_ok=False);remote='/tmp/thesis-rodinia/qualification-'+name
 cmd='mkdir -p '+remote+' && cd '+remote+' && sudo timeout -k 5 120 env VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_KERNEL_BATCH=0 VMWEAVE_MIRROR_DEVICE_VA=1 EXPERIMENT_REPEATS=1 LD_PRELOAD=/opt/vmweave/lib/libvmweave_guest.so LD_LIBRARY_PATH=/opt/vmweave/lib:/tmp/thesis-rodinia /tmp/thesis-rodinia/'+name+' '+shlex.join(args)
 p,rc=run('p0-rodinia-'+name,c['ssh']+[cmd],timeout=140)
 rows=[json.loads(s.split('EXPERIMENT_SAMPLE ',1)[1]) for s in (p/'stdout.txt').read_text().splitlines() if s.startswith('EXPERIMENT_SAMPLE ')]
 if rc==0:subprocess.run(c['scp']+['ubuntu@'+c['ip']+':'+remote+'/output-*.bin',str(out)],check=True)
 result={'group':'P0','phase':'qualification','vmi_uid':c['vmi_uid'],'not_formal_sample':True,'command_run_id':p.name,'workload':name,'args':args,'returncode':rc,'samples':rows,'correctness':'pending_independent_validation','binary_sha256':hashlib.sha256((ROOT/'build/rodinia'/name).read_bytes()).hexdigest(),'outputs':{f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in out.glob('output-*.bin')}}
 (out/'result.json').write_text(json.dumps(result,indent=2));print(json.dumps({'workload':name,'rc':rc,'outputs':len(result['outputs'])}),flush=True)
