import json,subprocess,time,hashlib,datetime,traceback
from pathlib import Path
from record import ROOT
from campaign_b import launch,validate,status
PYTHON='/home/ubuntu/taeuk/thesis-experiments/20261130-gpu1-v1/build/analysis-venv/bin/python'
try:
 while subprocess.run(['systemctl','--user','is-active','comm-20261201-main.service'],capture_output=True,text=True).stdout.strip() in ['active','activating']:time.sleep(5)
 assert subprocess.check_output(['systemctl','--user','show','comm-20261201-main.service','-p','ExecMainStatus','--value'],text=True).strip()=='0'
 v=json.loads((ROOT/'analysis/main/validation.json').read_text());assert v['valid_cells']==440 and v['legacy_valid']==40,v
 (ROOT/'analysis/main').rename(ROOT/'analysis/original-main-not-final')
 (ROOT/'analysis/original-main-not-final/README.txt').write_text('NOT FINAL: original B uses variable warmup-dependent sequence arguments. Its B rows are excluded. Final analysis/main is regenerated from explicit main-selection.json after corrected B completes. A/C rows remain eligible.\n')
 from prepare_vm import k,NS
 for vm in ['comm-1201-q-a','comm-1201-q-b','comm-1201-f-vm','comm-1201-f-b']:assert not isinstance(k('get','vmi',vm,'-n',NS,'--ignore-not-found','-o','json'),dict)
 launch('B-pilot',3);validate('B-pilot',3)
 subprocess.run(['python3',str(ROOT/'scripts/analyze_paths.py')],check=True)
 subprocess.run(['python3',str(ROOT/'scripts/summarize_diagnostics.py')],check=True)
 from select_results import select
 (ROOT/'analysis/pilot').rename(ROOT/'analysis/original-pilot-not-final')
 select('pilot','B-pilot','pilot',blocks=3)
 subprocess.run([PYTHON,str(ROOT/'scripts/analyze.py'),'pilot'],check=True)
 spec=json.loads((ROOT/'B-protocol.json').read_text());spec.update(status='frozen before corrected B main',frozen_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),pilot_validation='analysis/B-pilot-matched-output-validation.json')
 for n,h in spec['hashes'].items():assert hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h
 (ROOT/'B-protocol.json').write_text(json.dumps(spec,indent=2));(ROOT/'artifacts/B-main-frozen-protocol.json').write_text(json.dumps(spec,indent=2))
 launch('B-main',10);validate('B-main',10)
 from select_results import select
 select('main','B-main','main')
 subprocess.run([PYTHON,str(ROOT/'scripts/analyze.py'),'main'],check=True)
 subprocess.run(['python3',str(ROOT/'scripts/finish_campaign.py')],check=True)
except Exception as e:
 status(stage='B-correction',state='failed_not_complete',error=str(e));(ROOT/'analysis/B-pipeline-failure.json').write_text(json.dumps({'error':str(e),'traceback':traceback.format_exc()},indent=2));raise
