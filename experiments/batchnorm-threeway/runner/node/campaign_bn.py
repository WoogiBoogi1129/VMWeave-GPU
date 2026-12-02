import argparse,gzip,hashlib,json,shutil,subprocess as sp,sys,time,traceback
from record import ROOT
from stage_bn import remote
import flyt_pair_lifecycle as f
import vm_lifecycle as p
from reset_f_client import reset
from measure_service import measure
MODELS=['resnet18','densenet121','efficientnet_b0']
GROUPS=['N','F-SHM','P0']
def save(path,obj):path.write_text(json.dumps(obj,indent=2)+'\n')
def archive(path):
 with path.open('rb') as src,gzip.open(str(path)+'.gz','wb',compresslevel=4) as dst:shutil.copyfileobj(src,dst)
 path.unlink()
def stage_store(c):
 store=ROOT/'build/model-store'
 hashes={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in store.glob('*.mar')}
 query=sp.run(c['ssh']+['cd '+remote+'/build/model-store && sha256sum *.mar'],capture_output=True,text=True)
 if query.returncode or {x.split()[1]:x.split()[0] for x in query.stdout.splitlines()}!=hashes:
  sp.run(c['scp']+['-r',str(store),'ubuntu@'+c['ip']+':'+remote+'/build/'],check=True)
  raw=sp.check_output(c['ssh']+['cd '+remote+'/build/model-store && sha256sum *.mar'],text=True)
  assert {x.split()[1]:x.split()[0] for x in raw.splitlines()}==hashes
def one(group,b,stage,models,loads,existing=False):
 root=ROOT/'raw'; stem=f'{stage}-b{b:02d}-{group}'
 c=None; started=False
 marker=root/(stem+'-done.json')
 if marker.is_file():return json.loads(marker.read_text())['valid']
 results={}
 try:
  if group=='F-SHM':
   started=True
   c=json.loads((ROOT/'build/flyt-state.json').read_text()) if existing else f.start('a',root/(stem+'-start'))
  if group=='P0':
   started=True;c=p.start(root/(stem+'-start'),'bn-threeway-p')
  if c:stage_store(c)
  for model in models:
   out=root/f'{stage}-E2-b{b:02d}-{group}-{model}'
   try:
    if out.exists():raise FileExistsError(out)
    if group=='F-SHM':reset(c,root/(stem+'-'+model+'-manager'))
    results[model]=measure(group,b,stage,model,c,loads)
   except Exception as exc:
    save(root/(stem+'-'+model+'-failure.json'),dict(error=str(exc),trace=traceback.format_exc()));results[model]=False
   for path in out.glob('load-*/requests.jsonl'):archive(path)
   if (out/'warmup.jsonl').is_file():archive(out/'warmup.jsonl')
   print(stage,b,group,model,results[model],flush=True)
 finally:
  if started and group=='F-SHM':f.stop('a',root/(stem+'-stop'))
  if started and group=='P0':p.halt(root/(stem+'-stop'),'bn-threeway-p')
 valid=all(results.values()) and len(results)==len(models);save(marker,dict(group=group,block=b,valid=valid,models=results));return valid
if __name__=='__main__':
 arg=argparse.ArgumentParser();arg.add_argument('stage');arg.add_argument('--existing-f',action='store_true');arg.add_argument('--group',choices=GROUPS);arg.add_argument('--models',nargs='+',default=MODELS);arg.add_argument('--block',type=int,default=0);args=arg.parse_args()
 if args.stage!='main':
  assert args.group;sys.exit(0 if one(args.group,args.block,args.stage,args.models,[(.5,2),(2.,4)],args.existing_f) else 1)
 spec=json.loads((ROOT/'protocol.json').read_text());assert spec['frozen'] and spec['blocks']==10
 for b in range(spec['blocks']):
  for group in (GROUPS[b%3:]+GROUPS[:b%3]):
   models=MODELS[b%3:]+MODELS[:b%3]
   one(group,b,'main',models,[(.5,40),(2.,120)])
