"""Post-run auditing and self-contained result handoff, never marks partial work complete."""
from pathlib import Path
import subprocess,json,time,traceback,csv,hashlib,datetime,tarfile
from record import ROOT
from campaign import status
try:
 while subprocess.run(['systemctl','--user','is-active','comm-20261201-main.service'],capture_output=True,text=True).stdout.strip() in ['active','activating']:time.sleep(5)
 unit=json.loads(subprocess.check_output(['systemctl','--user','show','comm-20261201-main.service','-p','ExecMainStatus','--value'],text=True))
 assert unit==0,('main systemd exit',unit)
 v=json.loads((ROOT/'analysis/main/validation.json').read_text());assert v['valid_cells']==440 and v['failed_cells']==0 and v['legacy_valid']==40,v
 b=json.loads((ROOT/'analysis/B-main-matched-output-validation.json').read_text());assert b['status']=='PASS' and b['conditions']==120
 assert (ROOT/'analysis/main-selection.json').exists()
 status(stage='analysis',state='independent_audit_running',blocks=10)
 subprocess.run(['python3',str(ROOT/'scripts/audit_freeze.py')],check=True)
 subprocess.run(['python3',str(ROOT/'scripts/audit_results.py')],check=True)
 subprocess.run(['python3',str(ROOT/'scripts/write_report.py')],check=True)
 # Index failed qualification and preparation attempts without deleting any evidence.
 failures=[{'record_type':'protocol_deviation','path':'analysis/B-protocol-deviation.json','status':'excluded_and_remeasured','affected':'Original B only; A/C unchanged','note':'Numerical correctness passed, but measured sequence arguments/output depended on variable warmup count. Corrected B is selected explicitly.'}]
 for p in (ROOT/'raw').glob('*/result.json'):
  d=json.loads(p.read_text())
  if d.get('valid') is False:
   rc=d.get('returncode');failures.append({'path':str(p.relative_to(ROOT)),'status':'timeout' if rc==124 else 'correctness_failure' if rc==11 else 'path_unsupported' if rc==9 else 'preparation_failure','returncode':rc,'stage':'qualification' if 'qualification' in str(p) else 'measurement','retry':'Separate new prefix; never overwrite failed raw records'})
 for p in (ROOT/'raw').glob('*/run.json'):
  d=json.loads(p.read_text());rc=d.get('returncode',0)
  if rc:failures.append({'record_type':'failed_command_log','path':str(p.relative_to(ROOT)),'returncode':rc,'status':'timeout' if rc==124 else 'correctness_failure' if rc==11 else 'path_unsupported' if rc==9 else 'preparation_failure','note':'Command record may refer to a condition indexed separately; retain as provenance, not independent failed condition.'})
 for p in (ROOT/'raw').rglob('failure.json'):failures.append({'path':str(p.relative_to(ROOT)),**json.loads(p.read_text())})
 (ROOT/'analysis/failure-index.json').write_text(json.dumps(failures,indent=2))
 # Verify own VMIs and dynamic backend Pods are gone; persistent own disks remain for rerun.
 from prepare_vm import k,NS
 for name in ['comm-1201-q-a','comm-1201-q-b','comm-1201-f-vm','comm-1201-f-b']:assert not isinstance(k('get','vmi',name,'-n',NS,'--ignore-not-found','-o','json'),dict),name
 pods=k('get','pods','-n',NS,'-o','json')['items'];assert not any(x['metadata']['name'].startswith(('comm-1201-','virt-launcher-comm-1201-')) for x in pods)
 final={'own_VMI_count':0,'own_dynamic_pod_count':0,'persistent_resources':'Halted own VM objects/PVCs and tmpfs disks retained for reproducibility; no GPU worker or F backend left running. TMPFS is lost on host reboot.','gpu':subprocess.check_output(['nvidia-smi','-i','3','--query-gpu=uuid,memory.used,utilization.gpu','--format=csv,noheader'],text=True),'ended_utc':datetime.datetime.now(datetime.timezone.utc).isoformat()}
 (ROOT/'environment/final-resource-check.json').write_text(json.dumps(final,indent=2))
 for unit in ['bootstrap','qual-p','qual-f','qual-p2','qual-f2','pilot','main','B-correction']:
  p=subprocess.run(['journalctl','--user','-u','comm-20261201-'+unit+'.service','--no-pager','-o','short-iso'],capture_output=True,text=True);(ROOT/'environment'/('journal-'+unit+'.txt')).write_text(p.stdout+p.stderr)
 cmds={'source':['git','-C','/home/ubuntu/taeuk/.worktrees/thesis-20261130','status','--porcelain'],'publication':['git','-C','/home/ubuntu/taeuk/.worktrees/thesis-publication-20261201','status','--porcelain'],'original':['git','-C','/home/ubuntu/taeuk/flyt-k8s-poc-github','status','--porcelain']}
 (ROOT/'environment/final-repository-status.json').write_text(json.dumps({n:subprocess.check_output(c,text=True) for n,c in cmds.items()},indent=2))
 (ROOT/'README.md').write_text('# GPU 호출·배치·전송 비교\n\n최종 결과와 해석: [RESULTS.md](RESULTS.md)\n\n- A/C 명세: [protocol.json](protocol.json)\n- 수정 B 명세: [B-protocol.json](B-protocol.json)\n- 최종 원자료 선택·제외 기록: [analysis/main-selection.json](analysis/main-selection.json)\n- 실행물·환경: [environment/manifest.json](environment/manifest.json)\n- 요약 CSV와 그래프: [analysis/main](analysis/main)\n- 원자료: [raw](raw)\n- 독립 재계산: [analysis/independent-audit.json](analysis/independent-audit.json)\n- 실패·재시도: [analysis/failure-index.json](analysis/failure-index.json)\n\n과거 결과 디렉터리는 수정하지 않았다. 선택한 CUDA 사용자 라이브러리는 build/cuda-libs에 로컬 보존되지만 배포 압축본에서는 제외하며 SHA256은 환경 manifest에 있다. private SSH key와 VM 디스크는 압축본에 포함하지 않는다.\n')
 status(stage='complete',state='measurements_and_independent_audit_passed',main_blocks=10,main_valid_cells=440,legacy_valid_cells=40,pilot_blocks_per_experiment=3,corrected_B_blocks=10,failure_records=len(failures))
 # Content hash index excludes itself and redundant recreated plots, includes raw measurements.
 hashes=[]
 for p in sorted(ROOT.rglob('*')):
  rel=p.relative_to(ROOT)
  if p.is_file() and '__pycache__' not in rel.parts and not str(rel).startswith(('build/cuda-libs/','analysis/recreated/')) and p.name!='SHA256SUMS':hashes.append(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(rel))
 (ROOT/'SHA256SUMS').write_text('\n'.join(hashes)+'\n')
 deliver=ROOT.parent/'deliverables'/ROOT.name;deliver.mkdir(parents=True,exist_ok=True);archive=deliver/(ROOT.name+'-results.tar.gz')
 with tarfile.open(archive,'w:gz') as t:
  for p in sorted(ROOT.rglob('*')):
   rel=p.relative_to(ROOT)
   if p.is_file() and '__pycache__' not in rel.parts and not str(rel).startswith(('build/cuda-libs/','analysis/recreated/')):t.add(p,arcname=str(Path(ROOT.name)/rel),recursive=False)
 (deliver/'SHA256SUMS').write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  '+archive.name+'\n')
 print(json.dumps({'status':'complete','report':str(ROOT/'RESULTS.md'),'archive':str(archive)}),flush=True)
except Exception as e:
 previous=json.loads((ROOT/'STATUS.json').read_text())
 status(stage='needs_diagnosis',state='failed_not_complete',error=str(e),previous=previous)
 (ROOT/'analysis/pipeline-failure.json').write_text(json.dumps({'error':str(e),'traceback':traceback.format_exc()},indent=2));raise
