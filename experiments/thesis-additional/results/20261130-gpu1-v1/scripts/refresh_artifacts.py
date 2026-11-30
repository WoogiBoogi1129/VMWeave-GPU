import pathlib,json,hashlib,shutil,datetime
from record import ROOT
from prepare_vm import REPO
A=ROOT/'artifacts'
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return {'sha256':h.hexdigest(),'bytes':p.stat().st_size}
for p in (ROOT/'build').iterdir():
 if p.is_file() and p.suffix in ['.c','.cu','.properties','.Containerfile']:shutil.copy2(p,A/p.name)
for name in ['src','include','control']:
 shutil.copytree(REPO/'runtime/shm'/name,A/'runtime-source-evidence'/name,dirs_exist_ok=True,ignore=shutil.ignore_patterns('__pycache__'))
shutil.copy2(REPO/'runtime/shm/API_SUPPORT.md',A/'runtime-source-evidence/API_SUPPORT.md')
source=REPO/'experiments/ai-passthrough/results/20261026-rodinia-steady'
for name in ['src','reproduction']:
 shutil.copytree(source/name,A/'rodinia'/name,dirs_exist_ok=True)
for name in ['RODINIA-LICENSE','source-comparison.json','manifest.json']:shutil.copy2(source/name,A/'rodinia'/name)
shutil.copytree(ROOT/'build/sc-cpu-src',A/'sc-cpu-reference-src',dirs_exist_ok=True)
shutil.copytree(ROOT/'build/guest',A/'guest-executables',dirs_exist_ok=True)
shutil.copytree(ROOT/'build/rodinia',A/'rodinia-executables',dirs_exist_ok=True)
old=json.loads((ROOT/'artifacts.json').read_text());old['runtime_release_is_repository_release_record']=True;old['actual_runtime_evidence']='environment.json and raw/*generation*/worker-runtime.txt; old release deployment UIDs are not this campaign observations'
old['files']={str(p.relative_to(ROOT)):digest(p) for parent in [ROOT/'scripts',A] for p in parent.rglob('*') if p.is_file() and '__pycache__' not in str(p) and p.name!='provenance.json'}
old['library_files']={str(p):digest(p) for p in (ROOT/'build/cuda-libs').iterdir() if p.is_file()}
torch=pathlib.Path('/home/ubuntu/taeuk/flyt-k8s-poc-github/.local/thesis-isolation-20261012/bundle-stage/opt/torch-venv/lib/python3.10/site-packages/torch')
old['torch']={'version_file':(torch/'version.py').read_text(),'binary_files':{str(p.relative_to(torch)):digest(p) for p in (torch/'lib').iterdir() if p.is_file()},'origin':'Observed local bundle-stage; repository experiments/thesis-isolation/config/E2-environment.md identifies original extracted development container. Original custom PyTorch build patch/wheel recipe not recovered; not claimed stock PyTorch.'}
old['model_archive']={**digest(ROOT/'build/model-store/vgg11.mar'),'contains_weights':True,'included_in_result_bundle':False,'handler':'scripts/service_handler.py'}
(A/'flyt-selected-executables').mkdir(exist_ok=True)
for p in pathlib.Path('/tmp/vmweave-thesis-20261130/flyt-runtime').iterdir():
 if p.is_file() and not p.name.startswith('nvidia-') and 'candidate' not in p.name:shutil.copy2(p,A/'flyt-selected-executables'/p.name)
old['selected_flyt_runtime']={str(p.name):digest(p) for p in pathlib.Path('/tmp/vmweave-thesis-20261130/flyt-runtime').iterdir() if p.is_file()}
old['files'].update({str(p.relative_to(ROOT)):digest(p) for p in (A/'flyt-selected-executables').iterdir() if p.is_file()})
old['updated_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();(ROOT/'artifacts.json').write_text(json.dumps(old,indent=2))
print('Refreshed source, executable, library, model and script provenance')
