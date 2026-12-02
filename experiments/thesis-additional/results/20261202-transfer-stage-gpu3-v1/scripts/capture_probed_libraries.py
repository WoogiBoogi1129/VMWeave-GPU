from pathlib import Path
import json,hashlib,time,os
ROOT=Path(__file__).resolve().parents[1];out=ROOT/'environment/probed-library-hashes.json';found={}
for _ in range(600):
 for p in sorted((ROOT/'trace-jobs').glob('*.ready.json'),key=lambda p:p.stat().st_mtime,reverse=True):
  d=json.loads(p.read_text());g=d['group']
  if g in found:continue
  library=Path(d['library']);exe=Path('/proc')/str(d['pid'])/'root'/('opt/flyt-test/cricket-rpc-server' if g=='F-SHM' else 'opt/vmweave/bin/vmweave-shm-session-worker')
  try:
   found[g]={'source':str(p.relative_to(ROOT)),'library':str(library),'library_sha256':hashlib.sha256(library.read_bytes()).hexdigest(),'executable':str(exe),'executable_sha256':hashlib.sha256(exe.read_bytes()).hexdigest()};out.write_text(json.dumps(found,indent=2));os.chmod(out,0o644)
  except OSError:pass
 if len(found)==3:break
 time.sleep(1)
assert len(found)==3,found
