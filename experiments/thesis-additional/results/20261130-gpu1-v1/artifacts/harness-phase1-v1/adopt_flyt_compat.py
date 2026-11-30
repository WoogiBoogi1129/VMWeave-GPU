"""Use the repository's previously documented compatibility patch, unchanged."""
import pathlib,hashlib,json,shutil
from record import ROOT
source=pathlib.Path('/home/ubuntu/taeuk/flyt-k8s-poc-github/.local/flyt-compatibility-20261026/packages/flyt-compat-20261026');runtime=pathlib.Path('/tmp/vmweave-thesis-20261130/flyt-runtime');repo=pathlib.Path('/home/ubuntu/taeuk/.worktrees/thesis-20261130/experiments/thesis-isolation/evidence/20261026-flyt-compatibility')
out=ROOT/'artifacts/flyt-compat-20261026';out.mkdir(parents=True,exist_ok=False);shutil.copytree(repo/'patches',out/'patches');shutil.copy2(repo/'manifest.json',out/'source-manifest.json');shutil.copy2(repo/'BUILD.md',out/'BUILD.md');shutil.copy2(source/'manifest.json',out/'package-manifest.json');old=out/'baseline-binaries';old.mkdir()
records=[]
for f in ['cricket-client.so','cricket-rpc-server']:
 a=runtime/f;before=hashlib.sha256(a.read_bytes()).hexdigest();shutil.copy2(a,old/f);shutil.copy2(source/f,a);after=hashlib.sha256(a.read_bytes()).hexdigest();records.append({'file':f,'before_sha256':before,'after_sha256':after})
(out/'selection.json').write_text(json.dumps({'reason':'Known CUDA driver entrypoint/interior-pointer compatibility patch in the fixed repository; no new API implementation in this campaign. Restore current custom Torch loading without global LD_PRELOAD recursion. All affected F-SHM qualification and formal results must use this version; older qualification is not pooled.','changes':records},indent=2));print(json.dumps(records))
