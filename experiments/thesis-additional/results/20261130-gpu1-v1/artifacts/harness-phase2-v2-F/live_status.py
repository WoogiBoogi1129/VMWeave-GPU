"""Read-only measurement inspection; update only campaign status, never raw data."""
from pathlib import Path
import json,datetime
R=Path(__file__).resolve().parents[1];raw=R/'raw';counts={}
for exp,pattern,target in [('E1','main-E1-*/result.json',120),('E5b','main-E5b-*/result.json',80),('E3','main-E3-*/result.json',20),('E4','main-E4-b*/result.json',90)]:
 rows=[json.loads(p.read_text()) for p in raw.glob(pattern)];counts[exp]={'recorded':len(rows),'valid':sum(bool(x.get('valid')) for x in rows),'initial_plan':target}
rows=[c for p in raw.glob('main-E2-*/result.json') for c in json.loads(p.read_text())['cells']];counts['E2']={'recorded':len(rows),'valid':sum(x['valid_accuracy'] for x in rows),'initial_plan':60,'requests':sum(x['requests'] for x in rows),'correct_successes':sum(x['success_correct'] for x in rows),'transport_errors':sum(x['transport_errors'] for x in rows),'incorrect_outputs':sum(x['incorrect_outputs'] for x in rows)}
counts['E5a']={'recorded_reclaims':len(list(raw.glob('main-E5a-normal-*/result.json')))+len(list(raw.glob('main-E5a-active-*/reclaim/result.json'))),'initial_plan':10,'generation_smokes_including_initial':len(list(raw.glob('main-followup-b*.json')))}
counts['phase1_groups']=len(list(raw.glob('main-generation-*/group-complete.json')))
recent=[]
for p in sorted(raw.glob('20*/run.json'),reverse=True)[:30]:
 x=json.loads(p.read_text())
 if x.get('status')=='running':recent.append(x['run_id'])
report={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'counts':counts,'recent_running_commands':recent,'phase1_execution_finished':(R/'analysis/main-phase1-execution-complete.json').exists(),'E3_execution_finished':(R/'analysis/main-E3-execution-complete.json').exists(),'completion_requires_final_audit_and_cleanup':True}
(R/'analysis/live-progress.json').write_text(json.dumps(report,indent=2));s=json.loads((R/'STATUS.json').read_text());s.update(updated_utc=report['utc'],live_progress=report);(R/'STATUS.json').write_text(json.dumps(s,indent=2));print(json.dumps(report))
