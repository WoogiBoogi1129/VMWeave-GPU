import os,sys,json,pathlib,hashlib,subprocess,shlex
from record import ROOT,run
cases={'nw':['2048','10'],'lu':['-s','2064'],'srad':['2048','2048','0','127','0','127','0.5','2'],'sc':['10','20','256','65536','65536','1000','none','output.txt','1']}
s=json.loads((ROOT/'build/flyt-state.json').read_text())
for name,args in cases.items():
 out=ROOT/'raw'/('f-shm-rpcfix-qualification-'+name);out.mkdir(exist_ok=False);remote='/tmp/flyt-test/rpcfix-qualification-'+name
 cmd='mkdir -p '+remote+' && cd '+remote+' && sudo timeout -k 5 600 env -u LD_PRELOAD EXPERIMENT_REPEATS=1 LD_LIBRARY_PATH=/tmp/flyt-test /tmp/flyt-test/'+name+' '+shlex.join(args)
 p,rc=run('f-shm-rpcfix-rodinia-'+name,s['ssh']+[cmd],timeout=620)
 subprocess.run(s['scp']+['ubuntu@'+s['ip']+':'+remote+'/output-*.bin',str(out)],check=False)
 rows=[json.loads(x.split('EXPERIMENT_SAMPLE ',1)[1]) for x in (p/'stdout.txt').read_text().splitlines() if x.startswith('EXPERIMENT_SAMPLE ')]
 (out/'result.json').write_text(json.dumps({'group':'F-SHM-candidate','phase':'qualification','command_run_id':p.name,'returncode':rc,'samples':rows,'vmi_uid':s['vmi_uid'],'backend_uid':s['backend_uid'],'transport_validation':'pending'},indent=2))
 print(name,rc,flush=True)
 if rc:break
