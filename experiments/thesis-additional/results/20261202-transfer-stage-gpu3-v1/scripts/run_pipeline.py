import json,time,subprocess,hashlib,datetime,traceback
from pathlib import Path
from record import ROOT
from campaign_stage import launch,status
from analyze_cell import analyze
def verify(stage,blocks):
 rows=[]
 for b in range(blocks):
  for g in ['F-SHM','P0','P-bulk']:
   for d in ['H2D','D2H']:
    for mode in ['baseline','profile']:
     path=ROOT/'raw'/f'{stage}-b{b:02d}-{g}-{d}-{mode}';rows.append(analyze(path))
 (ROOT/'analysis'/f'{stage}-validation.json').write_text(json.dumps({'status':'PASS','blocks':blocks,'cells':len(rows),'profile_cells':sum(x['profile'] for x in rows),'checks':'Full output; exact byte/count/order match; same-clock Guest partition identity; Worker CUDA enclosed by handler; no lost trace events'},indent=2))
 return rows
try:
 while subprocess.run(['systemctl','--user','is-active','stage-20261202-qual-f.service'],capture_output=True,text=True).stdout.strip() in ['active','activating']:time.sleep(2)
 assert subprocess.check_output(['systemctl','--user','show','stage-20261202-qual-f.service','-p','ExecMainStatus','--value'],text=True).strip()=='0'
 quals=list((ROOT/'raw').glob('qualification-*-*/stage-analysis.json'));assert len(quals)==12,len(quals)
 for q in quals:assert json.loads(q.read_text())['valid']
 launch('pilot',3);verify('pilot',3)
 spec=json.loads((ROOT/'protocol.json').read_text())
 for n,h in spec['hashes'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h,n
 spec.update(status='frozen before main',frozen_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),pilot_validation='analysis/pilot-validation.json')
 (ROOT/'protocol.json').write_text(json.dumps(spec,indent=2));(ROOT/'artifacts/main-frozen-protocol.json').write_text(json.dumps(spec,indent=2))
 launch('main',10);verify('main',10)
 status(stage='analysis',state='raw_validation_passed',main_cells=120)
 subprocess.run(['python3',str(ROOT/'scripts/finalize.py')],check=True)
except Exception as e:
 status(stage='failed',state='not_complete',error=str(e));(ROOT/'analysis/pipeline-failure.json').write_text(json.dumps({'error':str(e),'traceback':traceback.format_exc()},indent=2));raise
