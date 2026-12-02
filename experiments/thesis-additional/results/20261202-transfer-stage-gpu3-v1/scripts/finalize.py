from pathlib import Path
import subprocess,json,datetime,time,hashlib,tarfile,traceback
from record import ROOT
from campaign_stage import status
from prepare_vm import k,NS
PY='/home/ubuntu/taeuk/thesis-experiments/20261130-gpu1-v1/build/analysis-venv/bin/python'
try:
 status(stage='analysis',state='regenerating_and_auditing')
 for stage in ['pilot','main']:subprocess.run([PY,str(ROOT/'scripts/analyze_all.py'),stage],check=True)
 subprocess.run(['python3',str(ROOT/'scripts/audit.py')],check=True)
 subprocess.run(['python3',str(ROOT/'scripts/write_report.py')],check=True)
 status(stage='cleanup',state='restoring_original_guest_broker')
 from restore_original_broker import restore
 restore()
 (ROOT/'trace-jobs/SHUTDOWN').touch()
 for _ in range(100):
  processes=subprocess.check_output(['ps','-eo','pid,args'],text=True)
  if str(ROOT/'scripts/root_collector.py') not in processes:break
  time.sleep(.2)
 else:raise RuntimeError('Root collector did not stop')
 for vm in ['comm-1201-q-a','comm-1201-q-b','comm-1201-f-vm','comm-1201-f-b']:assert not isinstance(k('get','vmi',vm,'-n',NS,'--ignore-not-found','-o','json'),dict),vm
 pods=k('get','pods','-n',NS,'-o','json')['items'];assert not any(x['metadata']['name'].startswith(('comm-1201-','virt-launcher-comm-1201-')) for x in pods)
 gpu=subprocess.check_output(['nvidia-smi','-i','3','--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader'],text=True)
 (ROOT/'environment/final-resource-check.json').write_text(json.dumps({'own_VMIs':0,'own_dynamic_pods':0,'root_collector_stopped':True,'original_broker_restored':True,'gpu':gpu,'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'retained':'Original owned halted VM objects/PVCs/tmpfs disks remain available; no global configuration changes.'},indent=2))
 for unit in ['stage-20261202-qual-f','stage-20261202-pipeline']:
  q=subprocess.run(['journalctl','--user','-u',unit+'.service','--no-pager','-o','short-iso'],capture_output=True,text=True);(ROOT/'environment'/('journal-'+unit+'.txt')).write_text(q.stdout+q.stderr)
 (ROOT/'analysis/failure-index.json').write_text(json.dumps([{'status':'preparation_failure','file':'raw/broker-restart-failure.txt','reason':'Original bootstrap prevents restart within same VM boot; no measurements collected in failed setup','resolution':'Fresh VMI; diagnostic mode chosen at connection entry, original processing path preserved when disabled'}],indent=2))
 (ROOT/'README.md').write_text('# 64 MiB 전송 내부 계측\n\n[결과·해석](RESULTS.md) · [재현 절차](REPRODUCE.md) · [명세](protocol.json)\n\n원자료 raw/, Worker 추적 trace-jobs/, CSV·그래프 analysis/main/, 독립 검산 analysis/independent-audit.json. 이전 A/B/C 결과는 수정하지 않았다. CUDA 사용자 라이브러리는 로컬 build/cuda-libs에 있으며 배포 압축본에서는 제외한다. 비밀번호·private SSH key·VM 디스크는 압축본에 포함하지 않는다.\n')
 status(stage='complete',state='measurements_audit_and_restoration_passed',pilot_cells=36,main_cells=120,main_blocks=10,profile_copies=960)
 def included(p):
  rel=p.relative_to(ROOT);return p.is_file() and '__pycache__' not in rel.parts and not str(rel).startswith(('build/cuda-libs/','analysis/recreated/'))
 files=sorted(p for p in ROOT.rglob('*') if included(p) and p!=ROOT/'SHA256SUMS')
 (ROOT/'SHA256SUMS').write_text('\n'.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(ROOT)) for p in files)+'\n')
 out=ROOT.parent/'deliverables'/ROOT.name;out.mkdir(parents=True,exist_ok=True);archive=out/(ROOT.name+'-results.tar.gz')
 with tarfile.open(archive,'w:gz') as t:
  for p in sorted(ROOT.rglob('*')):
   if included(p):t.add(p,arcname=str(Path(ROOT.name)/p.relative_to(ROOT)),recursive=False)
 (out/'SHA256SUMS').write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  '+archive.name+'\n')
 print(json.dumps({'status':'complete','report':str(ROOT/'RESULTS.md'),'archive':str(archive)}),flush=True)
except Exception as e:
 status(stage='failed',state='finalization_not_complete',error=str(e));(ROOT/'analysis/finalization-failure.json').write_text(json.dumps({'error':str(e),'traceback':traceback.format_exc()},indent=2));raise
