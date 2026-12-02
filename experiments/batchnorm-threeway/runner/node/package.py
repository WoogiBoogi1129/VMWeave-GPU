import zipfile,json,hashlib
from record import ROOT
from stage_bn import old,home
store=ROOT/'build/model-store';store.mkdir(exist_ok=True)
cache=home/'reports/bn-dev/models/build/model-cache/hub/checkpoints'
for model in ['resnet18','densenet121','efficientnet_b0']:
 native=json.loads((old/'raw'/('gpu3-native-model-'+model)/'result.json').read_text())
 weights=cache/native['weights_url'].split('/')[-1]
 assert hashlib.sha256(weights.read_bytes()).hexdigest()==native['weights_sha256']
 manifest=dict(runtime='python',archiverVersion='0.12.0',model=dict(modelName=model,serializedFile=weights.name,handler='service_handler.py',modelVersion='1.0'))
 with zipfile.ZipFile(store/(model+'.mar'),'w',compression=zipfile.ZIP_STORED) as z:
  z.write(weights,weights.name);z.write(ROOT/'scripts/service_handler.py','service_handler.py');z.writestr('MAR-INF/MANIFEST.json',json.dumps(manifest))
