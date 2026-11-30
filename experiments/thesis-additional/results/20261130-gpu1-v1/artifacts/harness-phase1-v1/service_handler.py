"""TorchServe handler: unchanged VGG11, GPU only; return full FP32 logits."""
import os,sys,types,pathlib,importlib,importlib.metadata,io,json
import numpy as np
import torch
class VGGHandler:
 def initialize(self,context):
  vision=pathlib.Path(os.environ['VISION_ROOT'])
  for name,path in [('torchvision',vision),('torchvision.models',vision/'models')]:
   m=types.ModuleType(name);m.__path__=[str(path)];m.__file__=str(path/'__init__.py');sys.modules[name]=m
   if name=='torchvision':m.__version__=importlib.metadata.version('torchvision')
   else:sys.modules['torchvision'].models=m
  torch.set_num_threads(4);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False;torch.backends.cudnn.benchmark=False
  if not torch.cuda.is_available():raise RuntimeError('GPU required; CPU fallback prohibited')
  mod=importlib.import_module('torchvision.models.vgg');self.model=mod.vgg11(weights=None)
  self.model.load_state_dict(torch.load(pathlib.Path(context.system_properties['model_dir'])/context.manifest['model']['serializedFile'],map_location='cpu',weights_only=True));self.model=self.model.eval().cuda()
  assert all(p.device.type=='cuda' for p in self.model.parameters())
  self.initialized=True
 def handle(self,data,context):
  if data is None:return None
  outputs=[]
  with torch.inference_mode():
   for row in data:
    body=row.get('body',row.get('data'));x=torch.from_numpy(np.load(io.BytesIO(body),allow_pickle=False))
    if x.shape!=(1,3,224,224) or x.dtype!=torch.float32:raise ValueError('Expected preprocessed FP32 [1,3,224,224]')
    y=self.model(x.cuda());torch.cuda.synchronize();assert y.device.type=='cuda'
    outputs.append({'model':'vgg11','device':str(y.device),'logits':y.cpu().numpy().reshape(-1).tolist()})
  return outputs
