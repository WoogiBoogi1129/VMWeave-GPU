import json,pathlib
R=pathlib.Path(__file__).resolve().parents[1];rows=[]
adopted=(R/'artifacts/flyt-cudnn-adoption.json').exists()
configs=[('N','gpu3-native-model-','',True),('P0','p0-model-','p0-isolated-',True),('F-SHM compatibility base','f-compat-model-','f-compat-model-',not adopted),('F-SHM first candidate','f-cudnn-candidate-model-','f-cudnn-candidate-model-',False),('F-SHM combined candidate','f-combined-model-','f-combined-model-',False),('F-SHM final candidate','f-final-candidate-model-','f-final-candidate-model-',adopted)]
for group,prefix,runprefix,selected in configs:
 for model in ['vgg11','resnet18','densenet121','efficientnet_b0']:
  f=R/'raw'/(prefix+model)/'result.json';x=json.loads(f.read_text()) if f.exists() else None
  runs=sorted((R/'raw').glob('*-'+runprefix+model+'-*/run.json')) if runprefix else [];run=json.loads(runs[-1].read_text()) if runs else None
  if not x and not run:continue
  base=json.loads((R/'raw'/('gpu3-native-model-'+model)/'result.json').read_text());status=x.get('status') if x else ('CRASH' if run['returncode'] in [139,-11] else 'FAILED_OR_NO_RESULT');row={'group':group,'model':model,'selected_revision':selected,'status':status,'correct':x.get('correct',False) if x else False,'max_absolute_error':x.get('max_absolute_error') if x else None,'weights':base['weights_enum'],'input_source':'fixed seed and official per-model preprocessing; exact input hash in Native qualification','result_file':str(f.relative_to(R)) if f.exists() else None,'command_run_file':str(runs[-1].relative_to(R)) if runs else None,'returncode':run.get('returncode') if run else None,'scope':'single forward qualification; not service performance','error':x.get('error') if x else 'Process terminated before result JSON; see original stderr/faulthandler stack'}
  if group=='P0' and model!='vgg11' and not row['correct']:row['support_evidence']='runtime/shm/API_SUPPORT.md excludes BatchNorm; isolated stack enters BatchNorm/cuDNN path. No CPU fallback or model rewrite.'
  rows.append(row)
if adopted:
 for row in list(rows):
  if row['group']=='F-SHM combined candidate' and row['model']!='vgg11':
   copy=dict(row);copy.update(group='F-SHM final candidate',selected_revision=True,status='NOT_RETESTED_FINAL_REVISION',correct=False,scope='Same cuDNN local-forwarding path failed in combined candidate; final module-handle repair does not add BatchNorm RPC. Earlier failure is linked, not relabeled as a final-revision test.',support_evidence='artifacts/flyt-batchnorm-diagnosis.json');rows.append(copy)
servicefile=R/'analysis/main/E2-blocks.json';service=json.loads(servicefile.read_text()) if servicefile.exists() else []
for row in rows:
 g={'N':'N','P0':'P0','F-SHM final candidate':'F-SHM'}.get(row['group']);cells=[c for c in service if c['group']==g] if row['selected_revision'] and row['model']=='vgg11' else []
 row.update(service_main_cells=len(cells),service_main_valid_cells=sum(c['valid_accuracy'] for c in cells),service_requests=sum(c['requests'] for c in cells),service_transport_errors=sum(c['transport_errors'] for c in cells),service_evidence='analysis/main/E2-blocks.json' if cells else None)
(R/'analysis/model-support.json').write_text(json.dumps(rows,indent=2));print(json.dumps(rows,indent=2))
