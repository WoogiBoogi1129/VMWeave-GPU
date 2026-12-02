"""Validate and publishable-export a completed prefix of a three-way campaign."""
import argparse
import csv
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('campaign', type=Path)
parser.add_argument('result', type=Path)
parser.add_argument('--blocks', type=int, required=True)
args=parser.parse_args()
tools=Path(__file__).resolve().parent
raw=args.campaign/'raw'
spec=json.loads((args.campaign/'protocol.json').read_text())
if not 1<=args.blocks<=spec['blocks']:
    parser.error('block count outside protocol')
failures=[]
with tempfile.TemporaryDirectory() as d:
    selected=Path(d)
    (selected/'raw').mkdir()
    for b in range(args.blocks):
        for group in spec['groups']:
            marker=f'main-b{b:02d}-{group}'
            done=json.loads((raw/(marker+'-done.json')).read_text())
            assert set(done['models'])==set(spec['models'])
            for model in spec['models']:
                gen=raw/f'main-E2-b{b:02d}-{group}-{model}'
                if not (gen/'result.json').exists():
                    failure=json.loads((raw/(marker+'-'+model+'-failure.json')).read_text())
                    failures.append([b,group,model,failure['error'].splitlines()[0][:240]])
                    continue
                assert sum(1 for _ in gen.glob('load-*/requests.jsonl.gz'))==len(spec['loads'])
                assert (gen/'warmup.jsonl.gz').is_file()
                (selected/'raw'/gen.name).symlink_to(gen.resolve(),target_is_directory=True)
    subprocess.run([sys.executable,tools/'export.py',selected,args.result,'--stage','main'],check=True)
if failures:
    with (args.result/'failures.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(['block','group','model','failure'])
        w.writerows(failures)
out=args.result/'tables'
cmd=[sys.executable,tools/'analyze.py','--raw',args.result/'raw']
subprocess.run([*cmd,'--out',out],check=True)
with tempfile.TemporaryDirectory() as tmp:
    subprocess.run([*cmd,'--out',tmp],check=True)
    for file in out.glob('*.csv'):
        assert file.read_bytes()==(Path(tmp)/file.name).read_bytes()
with (out/'blocks.csv').open() as f:
    rows=list(csv.DictReader(f))
assert len(rows)==(args.blocks*len(spec['models'])*len(spec['groups'])-len(failures))*len(spec['loads'])
counts={v['rps']:v['requests'] for v in spec['loads']}
assert all(int(r['requests'])==counts[float(r['rate_rps'])] for r in rows)
subprocess.run([sys.executable,tools/'plot.py',args.result],check=True)
subprocess.run([sys.executable,tools/'report.py',args.result,'--completed-blocks',str(args.blocks)],check=True)
files=sorted(p for p in args.result.rglob('*') if p.is_file() and p.name!='SHA256SUMS')
(args.result/'SHA256SUMS').write_text(''.join(
    f'{hashlib.sha256(p.read_bytes()).hexdigest()}  ./{p.relative_to(args.result)}\n' for p in files))
