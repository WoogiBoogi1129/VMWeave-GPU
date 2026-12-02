"""Publish request evidence and scoped deployment identifiers for fully recorded model runs."""
import argparse
import json
import shutil
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('campaign', type=Path)
parser.add_argument('dest', type=Path)
parser.add_argument('--stage', choices=['pilot', 'main', 'low', 'opt'], required=True)
args = parser.parse_args()
raw = args.campaign/'raw'
for result in sorted(raw.glob(f'{args.stage}-E2-*/result.json')):
    source = result.parent
    if not (source/'warmup.jsonl.gz').is_file() or any(
        not (folder/'requests.jsonl.gz').is_file() for folder in source.glob('load-*')
    ):
        continue
    target = args.dest/'raw'/source.name
    target.mkdir(exist_ok=True, parents=True)
    context = json.loads((source/'context.json').read_text())
    identity = context.get('identity') or {}
    fields = ('namespace', 'vm', 'vm_uid', 'vmi_uid', 'backend_uid', 'worker', 'worker_uid',
              'channel_uid', 'gpu_uuid', 'quota_mib', 'compute_units', 'hami')
    generation = {k: identity[k] for k in fields if k in identity}
    generation.update({k: context[k] for k in ('group', 'model', 'block', 'stage', 'started_ns')})
    if args.stage in ('low','opt') and identity:
        channel=identity.get('channel_status') or {}
        if channel:
            generation['allocation']={k:channel[k] for k in ('gpuUUID','compute','memoryMiB','phase') if k in channel}
        prefix=f"{args.stage}-b{context['block']:02d}-{context['group']}"
        if args.stage=='opt' and context['group'] in ('Opt','P0'):
            generation['broker_flags']=json.loads((raw/(prefix+'-flags.json')).read_text())
            command=context['command'][-1].split()
            for key in ('VMWEAVE_KERNEL_BATCH','VMWEAVE_BULK_COPY'):
                generation[key]=next(x.split('=')[1] for x in command if x.startswith(key+'='))
        guest=raw/(prefix+'-guest.json')
        if guest.is_file():
            generation['guest_verification']=json.loads(guest.read_text())
        sync=raw/(prefix+'-sync.json')
        if sync.is_file():
            generation['guest_sync']=json.loads(sync.read_text())
    (target/'generation.json').write_text(json.dumps(generation, indent=2)+'\n')
    for name in ('result.json', 'warmup.jsonl.gz'):
        shutil.copyfile(source/name, target/name)
    for folder in sorted(source.glob('load-*')):
        (target/folder.name).mkdir(exist_ok=True)
        for name in ('context.json', 'requests.jsonl.gz', 'validation.json'):
            shutil.copyfile(folder/name, target/folder.name/name)
