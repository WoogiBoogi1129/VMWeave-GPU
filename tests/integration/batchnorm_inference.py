"""Verify all FP32 inference outputs against an independent CPU formula."""
from contextlib import nullcontext
import argparse
import faulthandler
import json
import torch

faulthandler.enable()
parser = argparse.ArgumentParser()
parser.add_argument('--device', choices=['cpu', 'cuda'], required=True)
parser.add_argument('--channels', type=int, choices=[32, 64], required=True)
parser.add_argument('--seed', type=int, default=1130)
parser.add_argument('--explicit-stream', action='store_true')
args = parser.parse_args()
if args.explicit_stream and args.device != 'cuda':
    parser.error('--explicit-stream requires --device cuda')
torch.set_num_threads(2)
torch.manual_seed(args.seed)
torch.backends.cudnn.enabled = True
torch.backends.cudnn.benchmark = False
c = args.channels
x = torch.randn(1, c, 112, 112)
bn = torch.nn.BatchNorm2d(c).eval()
with torch.inference_mode():
    bn.running_mean.copy_(torch.linspace(-0.5, 1, c))
    bn.running_var.copy_(torch.linspace(0.2, 2, c))
    bn.weight.copy_(torch.linspace(-1, 2, c))
    bn.bias.copy_(torch.linspace(0.7, -0.1, c))
    def channel(tensor):
        return tensor.reshape(1, -1, 1, 1)
    expected = ((x.double() - channel(bn.running_mean.double()))
                / channel(torch.sqrt(bn.running_var.double() + bn.eps))
                * channel(bn.weight.double()) + channel(bn.bias.double())).float()
    bn = bn.to(args.device)
    x = x.to(args.device)
    if args.device == 'cuda':
        torch.cuda.synchronize()
    print('input and parameters ready; entering BatchNorm', flush=True)
    stream = torch.cuda.Stream() if args.explicit_stream else None
    with torch.cuda.stream(stream) if stream is not None else nullcontext():
        y = bn(x)
    if stream is not None:
        stream.synchronize()
    if args.device == 'cuda':
        torch.cuda.synchronize()
    assert y.device.type == args.device
    actual = y.cpu()
    torch.testing.assert_close(actual, expected, rtol=1e-4, atol=1e-4)
    print(json.dumps(dict(device=args.device, shape=list(actual.shape), epsilon=bn.eps,
                          seed=args.seed, explicit_stream=args.explicit_stream,
                          max_abs_error=(actual-expected).abs().max().item(), status='PASS')))
