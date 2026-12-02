"""Run the released model archive's handler and collect boundaries on the broker's guest clock."""
import importlib.util
import json
import sys
import tempfile
import time
import types
import zipfile
from pathlib import Path
import numpy as np

model, root, inp, reference = sys.argv[1:]
ref = np.load(reference).reshape(1000)
body = Path(inp).read_bytes()
with tempfile.TemporaryDirectory() as d, zipfile.ZipFile(Path(root)/'build/model-store'/(model+'.mar')) as archive:
    archive.extractall(d)
    manifest = json.loads(archive.read('MAR-INF/MANIFEST.json'))
    spec = importlib.util.spec_from_file_location('qualified_handler',Path(d)/'service_handler.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    handler = module.Classifier()
    ctx = types.SimpleNamespace(manifest=manifest,system_properties={'model_dir':d})
    results=[]
    begin=time.monotonic_ns()
    handler.initialize(ctx)
    results.append(dict(phase='init',begin=begin,end=time.monotonic_ns()))
    for phase in ['warmup','inference']:
        begin=time.monotonic_ns()
        result=handler.handle([{'body':body}],ctx)[0]
        end=time.monotonic_ns()
        a=np.asarray(result['logits'])
        assert result['device']=='cuda:0' and result['model']==model and a.shape==(1000,)
        assert np.allclose(a,ref,rtol=1e-4,atol=1e-4)
        results.append(dict(phase=phase,begin=begin,end=end,max_abs_error=float(np.max(np.abs(a-ref)))))
    print('BNRESULT '+json.dumps(results),flush=True)
