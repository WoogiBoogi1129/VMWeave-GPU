from pathlib import Path
import json,hashlib,datetime,subprocess,traceback
from record import ROOT
from campaign_stage import launch,status
from analyze_cell import analyze
try:
 for stage,blocks in [('pilot',3),('main',10)]:
  if stage=='main':
   spec=json.loads((ROOT/'protocol.json').read_text())
   for n,h in spec['hashes'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
   spec.update(status='frozen before main',frozen_utc=datetime.datetime.now(datetime.timezone.utc).isoformat());(ROOT/'protocol.json').write_text(json.dumps(spec,indent=2));(ROOT/'artifacts/main-frozen-protocol.json').write_text(json.dumps(spec,indent=2))
  launch(stage,blocks)
  paths=list((ROOT/'raw').glob(stage+'-b*/result.json'));assert len(paths)==12*blocks
  for p in paths:analyze(p.parent)
  (ROOT/'analysis'/(stage+'-validation.json')).write_text(json.dumps({'status':'PASS','blocks':blocks,'cells':len(paths)}))
 subprocess.run(['python3',str(ROOT/'scripts/finalize.py')],check=True)
except Exception as e:
 status(stage='failed',state='not_complete',error=str(e));(ROOT/'analysis/pipeline-failure.json').write_text(json.dumps({'error':str(e),'traceback':traceback.format_exc()},indent=2));raise
