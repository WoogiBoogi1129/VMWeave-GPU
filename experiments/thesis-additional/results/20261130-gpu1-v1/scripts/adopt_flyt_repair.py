import json,hashlib,pathlib,shutil,datetime,subprocess
from record import ROOT
x=json.loads((ROOT/'analysis/f-final-candidate-candidate-results.json').read_text())
assert x['cudnn']['returncode']==0 and x['module-file']['returncode']==0
m=json.loads((ROOT/'raw/f-final-candidate-model-vgg11/result.json').read_text());assert m['correct'] and m['status']=='PASS'
idle=subprocess.check_output(['nvidia-smi','-i','3','--query-compute-apps=pid','--format=csv,noheader'],text=True);assert not idle.strip()
d=pathlib.Path('/tmp/vmweave-thesis-20261130/flyt-runtime');backup=ROOT/'artifacts/flyt-before-local-repairs';backup.mkdir()
selected={}
for name,source in [('cricket-rpc-server',ROOT/'build/flyt-module-handle-candidate/cpu/cricket-rpc-server'),('cricket-client.so',ROOT/'build/flyt-module-file-candidate/cpu/cricket-client.so')]:
 shutil.copy2(d/name,backup/name);shutil.copy2(source,d/name);selected[name]={'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'source':str(source.relative_to(ROOT))}
record={'adopted':True,'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'configuration':'compatibility package plus three local correctness repairs','binaries':selected,'patches':['artifacts/flyt-cudnn-init-candidate.patch','artifacts/flyt-module-handle-candidate.patch','artifacts/flyt-module-file-return-candidate.patch'],'qualification':'analysis/f-final-candidate-candidate-results.json','vgg11_max_absolute_error':m['max_absolute_error'],'required_before_main':'three fresh revised F E1/TorchServe pilots','prior_pilot_F_excluded_from_selected_revision':True,'original_repository_unchanged':True}
(ROOT/'artifacts/flyt-cudnn-adoption.json').write_text(json.dumps(record,indent=2));print(json.dumps(record))
