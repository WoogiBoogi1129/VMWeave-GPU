"""Run offline analysis and scoped cleanup only after all GPU measurements finish."""
import pathlib,json,time,datetime,subprocess
from record import ROOT,run
deadline=time.monotonic()+10800
while not (ROOT/'analysis/remaining-execution-complete.json').exists():
 if time.monotonic()>deadline:raise TimeoutError('Measurement completion not observed; no premature finalization')
 time.sleep(5)
files=list((ROOT/'raw').glob('main-E4-b*/result.json'));assert len(files)==90 and all(json.loads(p.read_text())['valid'] for p in files),'E4 needs review before cleanup'
assert not subprocess.check_output(['nvidia-smi','-i','3','--query-compute-apps=pid','--format=csv,noheader'],text=True).strip()
python=str(ROOT/'build/analysis-venv/bin/python')
steps=[('collect-background',['python3',str(ROOT/'scripts/collect_background.py')],600),('refresh-artifacts',['python3',str(ROOT/'scripts/refresh_artifacts.py')],900),('reproduce-analysis',['env','ANALYSIS_PYTHON='+python,'bash',str(ROOT/'scripts/reproduce_analysis.sh')],900)]
for name,cmd,timeout in steps:
 p,rc=run('final-'+name,cmd,timeout=timeout)
 if rc:raise RuntimeError('Final analysis stopped; review '+p.name)
assert json.loads((ROOT/'analysis/main-audit.json').read_text())['all_passed'],'Identity/design audit failed'
p,rc=run('final-owned-object-cleanup',['python3',str(ROOT/'scripts/cleanup_owned.py')],timeout=900)
if rc:raise RuntimeError('Cleanup needs review: '+p.name)
report={'completed_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'all_measurement_cells_recorded':True,'offline_analysis_generated':True,'identity_design_audit_passed':True,'owned_Kubernetes_objects_cleanup_finished':True,'remaining':['Inspect generated figures and final scientific summaries','Remove only remaining owned temporary files after preserving required artifacts','Privacy review and final status','Build archives and verify extraction checksums and offline analysis reproduction']}
(ROOT/'analysis/postmeasurement-processing.json').write_text(json.dumps(report,indent=2));s=json.loads((ROOT/'STATUS.json').read_text());s['postmeasurement_processing']=report;s['overall_stage']='measurements_and_analysis_done_delivery_review_pending';(ROOT/'STATUS.json').write_text(json.dumps(s,ensure_ascii=False,indent=2));print('ANALYSIS_AND_KUBERNETES_CLEANUP_COMPLETE; DELIVERY_REVIEW_PENDING',flush=True)
