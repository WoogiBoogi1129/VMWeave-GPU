"""Single-image FP32 classification. Torchvision's own loader handles historical checkpoint keys."""
import importlib
import importlib.metadata
import io
import os
from pathlib import Path
import sys
import tempfile
import types

import numpy as np
import torch

MODELS = {'resnet18': ('resnet', 'ResNet18_Weights'),
          'densenet121': ('densenet', 'DenseNet121_Weights'),
          'efficientnet_b0': ('efficientnet', 'EfficientNet_B0_Weights')}

class Classifier:
    def initialize(self, context):
        vision = Path(os.environ['VISION_ROOT'])
        for name, path in [('torchvision', vision), ('torchvision.models', vision/'models')]:
            module = types.ModuleType(name)
            module.__path__ = [str(path)]
            module.__file__ = str(path/'__init__.py')
            sys.modules[name] = module
            if name == 'torchvision':
                module.__version__ = importlib.metadata.version(name)
            else:
                sys.modules['torchvision'].models = module
        torch.set_num_threads(4)
        torch.backends.cuda.matmul.allow_tf32 = False
        torch.backends.cudnn.allow_tf32 = False
        torch.backends.cudnn.benchmark = False
        if not torch.cuda.is_available():
            raise RuntimeError('CUDA required')
        entry = context.manifest['model']
        self.name = entry['modelName']
        mod, enum = MODELS[self.name]
        factory = importlib.import_module('torchvision.models.' + mod)
        weights = getattr(factory, enum).IMAGENET1K_V1
        checkpoint = Path(context.system_properties['model_dir']) / entry['serializedFile']
        assert checkpoint.is_file() and checkpoint.name == weights.url.rsplit('/', 1)[1]
        previous = torch.hub.get_dir()
        try:
            with tempfile.TemporaryDirectory() as tmp:
                p = Path(tmp)/'checkpoints'
                p.mkdir()
                (p/checkpoint.name).symlink_to(checkpoint.resolve())
                torch.hub.set_dir(tmp)
                self.model = getattr(factory, self.name)(weights=weights, progress=False).eval().cuda()
        finally:
            torch.hub.set_dir(previous)
        assert all(p.device.type == 'cuda' for p in self.model.parameters())
        self.initialized = True

    def handle(self, data, context):
        if data is None:
            return None
        outputs = []
        with torch.inference_mode():
            for row in data:
                x = torch.from_numpy(np.load(io.BytesIO(row.get('body', row.get('data'))), allow_pickle=False))
                if tuple(x.shape) != (1,3,224,224) or x.dtype != torch.float32:
                    raise ValueError('Expected one preprocessed FP32 image')
                y = self.model(x.cuda())
                torch.cuda.synchronize()
                assert y.device.type == 'cuda'
                outputs.append(dict(model=self.name, device=str(y.device), logits=y.cpu().flatten().tolist()))
        return outputs
