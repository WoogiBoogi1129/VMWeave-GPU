"""Unmodified torchvision classification model definitions, fixed pretrained weights.
The package bootstrap skips optional torchvision C++ operator registration because
this custom Torch build is ABI-incompatible with the torchvision binary wheel.
No model layer/operator is replaced. This is not full torchvision/TorchServe support.
"""
import sys,types,pathlib,importlib,importlib.metadata,hashlib,json,time,os,traceback
import faulthandler;faulthandler.enable()
import torch,numpy as np
root=pathlib.Path(os.environ.get('CAMPAIGN_ROOT','/campaign'));vision=pathlib.Path(os.environ.get('VISION_ROOT','/usr/local/lib/python3.10/dist-packages/torchvision'))
for name,path in [('torchvision',vision),('torchvision.models',vision/'models')]:
 m=types.ModuleType(name);m.__path__=[str(path)];m.__file__=str(path/'__init__.py');sys.modules[name]=m
 if name=='torchvision':m.__version__=importlib.metadata.version('torchvision')
 else:sys.modules['torchvision'].models=m
models=[('vgg','vgg11','VGG11_Weights','IMAGENET1K_V1'),('resnet','resnet18','ResNet18_Weights','IMAGENET1K_V1'),('densenet','densenet121','DenseNet121_Weights','IMAGENET1K_V1'),('efficientnet','efficientnet_b0','EfficientNet_B0_Weights','IMAGENET1K_V1')]
torch.set_num_threads(4);torch.manual_seed(1130);torch.backends.cuda.matmul.allow_tf32=False;torch.backends.cudnn.allow_tf32=False
# Legacy convolution mode is a declared common condition for intended N/P pairing.
torch.backends.cudnn.benchmark=False
torch.backends.cudnn.enabled=True
os.environ['TORCH_HOME']=str(root/'build/model-cache')
for module,name,enum,weight in models:
 if os.environ.get('MODEL_ONLY') and name!=os.environ['MODEL_ONLY']:continue
 d=root/'raw'/(os.environ.get('RESULT_PREFIX','gpu3-native-model-')+name);d.mkdir(exist_ok=False)
 rec={'group':os.environ.get('GROUP','N'),'stage':'qualification','model':name,'weights_enum':enum+'.'+weight,'torch':torch.__version__,'torchvision':importlib.metadata.version('torchvision'),'cuda':torch.version.cuda,'cudnn':torch.backends.cudnn.version(),'precision':'FP32','batch':1,'not_service_result':True,'not_formal_sample':True,'rtol':1e-4,'atol':1e-4,'fallback':False,'loader_limitation':'torchvision package initializer bypassed; model source and operators unmodified'}
 try:
  mod=importlib.import_module('torchvision.models.'+module);weights=getattr(getattr(mod,enum),weight);rec['weights_url']=weights.url
  rec['model_source_sha256']=hashlib.sha256(pathlib.Path(mod.__file__).read_bytes()).hexdigest()
  torch.manual_seed(1130);img=torch.rand(3,256,256);x=weights.transforms()(img).unsqueeze(0).contiguous();np.save(d/'input.npy',x.numpy());rec['preprocessing']=repr(weights.transforms())
  model=getattr(mod,name)(weights=weights,progress=False).eval();rec['parameter_count']=sum(p.numel() for p in model.parameters())
  with torch.inference_mode():
   cpu=model(x);model=model.cuda();assert all(p.device.type=='cuda' for p in model.parameters());gpu_x=x.cuda();torch.cuda.synchronize();t=time.monotonic_ns();gpu=model(gpu_x);torch.cuda.synchronize();rec['single_forward_ns']=time.monotonic_ns()-t;assert gpu.device.type=='cuda';gpu=gpu.cpu()
  np.save(d/'cpu.npy',cpu.numpy());np.save(d/'gpu.npy',gpu.numpy());rec['max_absolute_error']=(gpu-cpu).abs().max().item();rec['correct']=bool(torch.allclose(gpu,cpu,rtol=1e-4,atol=1e-4));rec['cpu_top1']=cpu.argmax().item();rec['gpu_top1']=gpu.argmax().item();rec['status']='PASS' if rec['correct'] else 'CORRECTNESS_MISMATCH';rec['memory_allocated']=torch.cuda.memory_allocated();rec['memory_reserved']=torch.cuda.memory_reserved()
  checkpoint=root/'build/model-cache/hub/checkpoints'/weights.url.rsplit('/',1)[1];rec['weights_sha256']=hashlib.sha256(checkpoint.read_bytes()).hexdigest();rec['input_sha256']=hashlib.sha256((d/'input.npy').read_bytes()).hexdigest()
  del model,gpu_x,cpu,gpu;torch.cuda.empty_cache()
 except Exception as e:rec.update(status='FAILED',error=str(e),traceback=traceback.format_exc())
 (d/'result.json').write_text(json.dumps(rec,indent=2));print(json.dumps(rec),flush=True)
