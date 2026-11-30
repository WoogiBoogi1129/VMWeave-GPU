import pathlib,json,subprocess,shlex,hashlib,time
from record import ROOT,run
CASES={'nw':['2048','10'],'lu':['-s','2064'],'srad':['2048','2048','0','127','0','127','0.5','2'],'sc':['10','20','256','65536','65536','1000','none','output.txt','1']}
GPU='GPU-1b4de6a0-88ae-4004-98b9-035906a2473f'
ENV='VMWEAVE_BROKER_SOCKET=/run/vmweave/gpu.sock VMWEAVE_MIRROR_DEVICE_VA=1 VMWEAVE_KERNEL_BATCH=0 LD_PRELOAD=/opt/vmweave/lib/libvmweave_guest.so LD_LIBRARY_PATH=/opt/vmweave/lib:/tmp/thesis-rodinia'
def measure(group,block,stage,c=None,warmups=None):
 results=[]
 for name,args in CASES.items():
  warm=(warmups or {}).get(name,2);count=warm+1;repeat_env=count-2
  out=ROOT/'raw'/f'{stage}-E1-b{block:02d}-{group}-{name}';out.mkdir(exist_ok=False)
  if group=='N':
   command=['taskset','-c','32-39','env','-u','LD_PRELOAD','CUDA_VISIBLE_DEVICES='+GPU,'EXPERIMENT_REPEATS='+str(repeat_env),'LD_LIBRARY_PATH='+str(ROOT/'build/cuda-libs'),str(ROOT/'build/rodinia'/name),*args]
   p,rc=run(f'{stage}-E1-b{block:02d}-N-{name}',command,cwd=out,timeout=600)
  else:
   folder='/tmp/thesis-rodinia' if group=='P0' else '/tmp/flyt-test';remote=folder+'/'+out.name;env=ENV if group=='P0' else '-u LD_PRELOAD LD_LIBRARY_PATH=/tmp/flyt-test'
   command=c['ssh']+['mkdir -p '+remote+' && cd '+remote+' && sudo timeout -k 5 600 env '+env+' EXPERIMENT_REPEATS='+str(repeat_env)+' '+folder+'/'+name+' '+shlex.join(args)]
   p,rc=run(out.name,command,timeout=630)
   subprocess.run(c['scp']+['ubuntu@'+c['ip']+':'+remote+'/output-*.bin',str(out)],capture_output=True,timeout=60)
  rows=[json.loads(x.split('EXPERIMENT_SAMPLE ',1)[1]) for x in (p/'stdout.txt').read_text().splitlines() if x.startswith('EXPERIMENT_SAMPLE ')]
  for row in rows:row['source_declared_warmup']=row['warmup'];row['warmup']=row['iteration']<warm
  validation=subprocess.run([str(ROOT/'build/analysis-venv/bin/python'),str(ROOT/'scripts/validate_outputs.py'),str(out),name,str(count),str(warm)],env={**__import__('os').environ,'OPENBLAS_NUM_THREADS':'4'},capture_output=True,text=True,timeout=60)
  (out/'validation-command.json').write_text(json.dumps({'rc':validation.returncode,'stdout':validation.stdout,'stderr':validation.stderr},indent=2))
  valid=rc==0 and validation.returncode==0 and len(rows)==count and sum(not x['warmup'] for x in rows)==1
  record={'experiment':'E1','stage':stage,'block':block,'group':group,'workload':name,'command_run_id':p.name,'returncode':rc,'valid':valid,'samples':rows,'identity':c,'gpu_uuid':GPU,'binary_sha256':hashlib.sha256((ROOT/'build/rodinia'/name).read_bytes()).hexdigest(),'not_independent_warmups':True,'protocol_warmups':warm,'application_repeat_env':repeat_env,'warmup_label_note':'Original stdout warmup flags are preserved; analysis labels follow fixed protocol iteration index.'}
  (out/'result.json').write_text(json.dumps(record,indent=2));results.append(record);print(json.dumps({'stage':stage,'block':block,'group':group,'workload':name,'valid':valid}),flush=True)
 return results
