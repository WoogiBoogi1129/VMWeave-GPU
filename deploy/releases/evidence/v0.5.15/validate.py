"""Verify release identities and compare deployed VM outputs to the saved Native run."""
import hashlib
import json
from pathlib import Path

evidence = Path(__file__).resolve().parent
root = evidence.parents[3]
runtime = json.loads((root / 'deploy/releases/v0.5.15.json').read_text())
plugin = json.loads((root / runtime['devicePluginRecord']).read_text())
v = json.loads((evidence / 'validation.json').read_text())

assert v['status'] == 'PASS'
assert v['publishedSource'] == runtime['sourceRevision'] == plugin['sourceRevision']
assert v['broker']['librarySHA256'] == runtime['guestLibrarySHA256'] == plugin['guestLibrarySHA256']
assert v['channel'] == 'Ready' and v['vmiPhase'] == 'Running'
assert v['broker']['ready'] and not v['broker']['activeClient']
assert v['resourceBefore'] == v['resourceAfter']
assert v['resourceAfter']['compute'] == 25 and v['resourceAfter']['memoryMiB'] == 1024
assert v['slots'] == v['broker']['maxClients'] == 1 and v['allocatable'] == '1'
assert len(v['control']) == 2
for pod, ref in [(v['worker'], runtime['images']['worker']),
                 (v['plugin'], plugin['images']['plugin']['reference']),
                 *((p, runtime['images']['operator']) for p in v['control'])]:
    assert pod['ready'] and pod['image'] == ref and pod['imageID'].endswith(ref.split('@')[1])
assert v['helper'] == runtime['images']['helper'] and v['hook'] == runtime['images']['hook']
assert v['helm'] == runtime['helmReleases']
assert [h['chart'] for h in v['helm']] == ['vmweave-operator-0.5.15', 'vmweave-device-plugin-0.1.6']
assert all(c['result'] == 'success' for c in v['tagBuildChecks'])
recovery = v['imagePublishRecovery']
assert recovery['failed']['conclusion'] == 'failure'
assert recovery['recovered']['conclusion'] == 'success'
assert recovery['builtSource'] == runtime['sourceRevision']
assert {(p['shape'][1], p['explicit_stream']) for p in v['probes']} == {(64, False), (32, True)}
assert all(p['status'] == 'PASS' and p['max_abs_error'] <= 1e-4 for p in v['probes'])
assert {r['model'] for r in v['models']} == {'resnet18', 'densenet121', 'efficientnet_b0'}
for row in v['models']:
    native = root / 'experiments/thesis-additional/results/20261130-gpu1-v1/raw' / ('gpu3-native-model-' + row['model'])
    original = json.loads((native / 'result.json').read_text())
    assert row['status'] == 'PASS' and row['bitwiseEqualNativeGPU3']
    assert row['cpu_top1'] == row['gpu_top1'] == original['gpu_top1']
    assert row['weights_sha256'] == original['weights_sha256']
    for name in ['cpu.npy', 'gpu.npy', 'input.npy']:
        assert hashlib.sha256((native / name).read_bytes()).hexdigest() == row['hashes'][name]
assert {s['name'] for s in v['guestPodTests']} == {'ptx-copy', 'sgemm'}
assert all(s['result']['status'] == 'PASS' and s['exitCode'] == 0 and s['brokerIdle'] for s in v['guestPodTests'])
print('PASS paired images, deployment, BatchNorm, three model hashes, nested GPU Pods and idle broker')
