from pathlib import Path
import shutil,json,sys,datetime,hashlib
ROOT=Path(__file__).resolve().parents[1];new=Path(sys.argv[1]).resolve();new.mkdir(exist_ok=False)
for n in ['raw','analysis','environment','artifacts','trace-jobs','build']:(new/n).mkdir()
shutil.copytree(ROOT/'scripts',new/'scripts',ignore=shutil.ignore_patterns('__pycache__'))
for n in ['guest','cuda-libs','rodinia']:shutil.copytree(ROOT/'build'/n,new/'build'/n)
for n in ['guest_broker.original.py','guest_broker.profile.py','client_stage.c','flyt-state.json','flyt-pair-b-state.json']:shutil.copy2(ROOT/'build'/n,new/'build'/n)
for n in ['parent.json','baseline-code-equivalence.json']:shutil.copy2(ROOT/'environment'/n,new/'environment'/n)
spec=json.loads((ROOT/'protocol.json').read_text());spec.update(status='pilot protocol for repeat',created_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),qualified_source_campaign=str(ROOT));spec.pop('frozen_utc',None)
for n,h in spec['hashes'].items():assert hashlib.sha256((new/n).read_bytes()).hexdigest()==h,n
(new/'protocol.json').write_text(json.dumps(spec,indent=2));(new/'artifacts/pilot-protocol.json').write_text(json.dumps(spec,indent=2))
for n in ['REPRODUCE.md']:shutil.copy2(ROOT/n,new/n)
print(new)
