"""Retain all failed commands; automatic categories are provisional, not proven causes."""
import pathlib,json,csv
R=pathlib.Path(__file__).resolve().parents[1];rows=[]
for p in sorted((R/'raw').glob('*/run.json')):
 x=json.loads(p.read_text());rc=x.get('returncode')
 if rc in [0,None]:continue
 stderr=(p.parent/'stderr.txt').read_text(errors='replace') if (p.parent/'stderr.txt').exists() else '';stdout=(p.parent/'stdout.txt').read_text(errors='replace') if (p.parent/'stdout.txt').exists() else '';message=stderr+'\n'+stdout
 category='execution failure; needs specific diagnosis'
 if rc==124 or 'TimeoutError' in message:category='timeout'
 elif 'Permission denied' in message or 'permission denied' in message or 'not permitted' in message:category='environment/permission'
 elif 'No such file' in message or 'not found' in message:category='environment/missing artifact'
 elif 'undefined symbol' in message or 'cannot find -l' in message or 'fatal error:' in message:category='build/ABI'
 elif 'INCORRECT' in message or 'mismatch' in message:category='accuracy mismatch'
 elif 'Segmentation fault' in message or rc in [139,-11]:category='API/ABI execution crash'
 elif 'No route to host' in message or 'Connection refused' in message:category='transport/connection'
 elif rc in [-2,-15,130,143]:category='controlled or external interruption; consult linked diagnosis'
 rows.append({'run_id':x['run_id'],'stage':x.get('stage'),'returncode':rc,'provisional_category':category,'diagnosis_scope':'automatic text triage, consult exact original logs and analysis preparation diagnoses','run_file':str(p.relative_to(R)),'stderr_file':str((p.parent/'stderr.txt').relative_to(R)),'retry_of':x.get('retry_of')})
for p in sorted((R/'raw').glob('*model*/result.json')):
 x=json.loads(p.read_text())
 if x.get('status')=='FAILED':rows.append({'run_id':p.parent.name,'stage':'qualification','returncode':None,'provisional_category':'model execution failure','diagnosis_scope':x.get('error'),'run_file':str(p.relative_to(R))})
reviewfile=R/'analysis/reviewed-failure-groups.json';reviews=json.loads(reviewfile.read_text()) if reviewfile.exists() else []
for row in rows:
 matches=[r for r in reviews if row['run_id'] in r['failed_run_ids']]
 row['reviewed_diagnosis_ids']=[r['diagnosis_id'] for r in matches]
 row['reviewed_category']=[r['category'] for r in matches]
 row['reviewed_evidence']='analysis/reviewed-failure-groups.json' if matches else None
 row['followup_evidence']=[f for r in matches for f in r['followup_evidence']]
(R/'analysis/failure-ledger.json').write_text(json.dumps(rows,indent=2));keys=list(dict.fromkeys(k for r in rows for k in r));f=(R/'analysis/failure-ledger.csv').open('w',newline='');w=csv.DictWriter(f,keys);w.writeheader();w.writerows(rows);f.close();print('Failure records',len(rows))
