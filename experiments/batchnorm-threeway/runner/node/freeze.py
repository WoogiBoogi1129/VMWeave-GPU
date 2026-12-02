from record import ROOT
import hashlib,json,datetime
from stage_bn import old,home
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
names=['resnet18','densenet121','efficientnet_b0']; groups=['N','F-SHM','P0']
for g in groups:
 m=json.loads((ROOT/'raw'/('pilot-b00-'+g+'-done.json')).read_text());assert m['valid'] and set(m['models'])==set(names)
for m in names:
 x=json.loads((ROOT/'raw'/('bn-rpc-'+m)/'result.json').read_text());assert x['status']=='PASS'
files=[ROOT/'build/client/cpu/cricket-client.so',ROOT/'build/server/cpu/cricket-rpc-server',
       ROOT/'build/guest0514/libvmweave_guest.so',*sorted((ROOT/'build/model-store').glob('*.mar')),*[ROOT/'scripts'/f for f in ['campaign_bn.py','measure_service.py','service_handler.py','service_load.py','validate_service.py']]]
policy=dict(frozen=True,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),blocks=10,groups=groups,models=names,order='Groups and model order rotate by block. On each group generation, newly start each model service. No concurrent GPU service.',loads=[dict(rps=.5,requests=40),dict(rps=2,requests=120)],timeout_s=60,warmup='Model READY, then >=10 requests and >=2s; separately validate all warmup and measured logits',input='seed 1130, original preprocessed FP32 [1,3,224,224] from E2, one worker, batch one',precision='torch.inference_mode, cuDNN enabled, TORCH_CUDNN_V8_API_DISABLED=1, TF32 disabled',artifacts={str(f.relative_to(ROOT)):sha(f) for f in files},acceptance='device cuda:0, matching model name, all 1000 logits vs per-model CPU reference rtol=atol=1e-4. Report timeouts, wrong values and successes separately; no measurement retries to replace failed requests.',statistics='p95/p99 linear interpolation over correct responses per block. Mean, sample SD across blocks. Correct throughput over first dispatch to last completion. P95 ratios paired only between all-correct blocks.',gpu='GPU-1b4de6a0-88ae-4004-98b9-035906a2473f',resources='Native direct single GPU unrestricted, taskset 32-39. Both VMs 8 vCPU, 16GiB, unpinned. F 94 SM/8192MiB via MPS, P0 HAMi 50/8192MiB; P0 bulk and batch disabled. Default FLYT ERROR build; detailed BN trace only during preflight.',stack=dict(torch='2.11.0+flyt.cu128',torchvision='0.22.1',torchserve='0.12.0',runtime='v0.5.14',worker='sha256:8b177b83d5ca27d5224f7656c4bd98db40ad4829def5cba9b92eb4b83cc9c969'))
with (ROOT/'protocol.json').open('x') as f:json.dump(policy,f,indent=2);f.write('\n')
