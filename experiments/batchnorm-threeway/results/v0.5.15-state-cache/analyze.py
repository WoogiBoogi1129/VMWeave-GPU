"""Recompute block estimates from HTTP response payloads and the CPU references."""
import csv
import gzip
import json
from pathlib import Path
import statistics as st
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent
models = ['resnet18', 'densenet121', 'efficientnet_b0']
groups = ['F-SHM', 'Wire', 'Auto']
blocks = []
pairs = []
def write(name, rows):
    with (root / name).open('w') as f:
        w = csv.DictWriter(f, rows[0].keys())
        w.writeheader()
        w.writerows(rows)

for path in sorted((root/'raw').glob('b*-*-*/measured.jsonl.gz')):
    block, group, model = path.parent.name.split('-', 1)[0], *path.parent.name.split('-', 1)[1].rsplit('-', 1)
    ref = np.load(root/'refs'/(model+'.npy'), allow_pickle=False).reshape(1000)
    warm = correct = failures = wrong = 0
    times = []
    max_error = 0
    for filename in ['warmup', 'measured']:
        rows = [json.loads(line) for line in gzip.open(path.parent/(filename+'.jsonl.gz'), 'rt')]
        for row in rows:
            body = row.get('response', {})
            logits = np.array(body.get('logits', []))
            valid = (row.get('status') == 200 and body.get('device') == 'cuda:0'
                     and body.get('model') == model and logits.shape == (1000,)
                     and np.allclose(logits, ref, atol=1e-4, rtol=1e-4))
            if valid:
                max_error = max(max_error, float(abs(logits-ref).max()))
            if filename == 'warmup':
                if not valid:
                    raise ValueError(f'{path.parent.name} incorrect warmup {row["request_id"]}')
                warm += 1
            elif valid:
                correct += 1
                assert row['end_ns'] - row['start_ns'] == row['latency_ns']
                times.append(row['latency_ns'] / 1e6)
            elif row.get('status') == 200:
                wrong += 1
            else:
                failures += 1
    assert warm >= 10 and correct+wrong+failures == 8
    blocks.append(dict(block=block,group=group,model=model,warmup=warm,correct=correct,wrong=wrong,errors=failures,
                       p50_ms=float(np.median(times)) if times else None,
                       p95_ms=float(np.percentile(times,95)) if times else None,max_abs_error=max_error))
assert len(blocks)==27 and len({(r['block'],r['model'],r['group']) for r in blocks})==27
write('blocks.csv', blocks)
for block in ['b00','b01','b02']:
    for model in models:
        cells = {r['group']:r for r in blocks if r['block']==block and r['model']==model}
        for top,base in [('Auto','F-SHM'),('Auto','Wire'),('Wire','F-SHM')]:
            ok = cells[top]['correct']==cells[base]['correct']==8
            pairs.append(dict(block=block,model=model,ratio=f'{top}/{base}',p95_ratio=cells[top]['p95_ms']/cells[base]['p95_ms'] if ok else None))
write('paired.csv', pairs)
summary=[]
fig,ax=plt.subplots(figsize=(8.2,4.5),layout='constrained')
for i,g in enumerate(groups):
    avg=[];error=[]
    for model in models:
        cells=[r for r in blocks if r['model']==model and r['group']==g and r['correct']==8]
        values=[r['p95_ms'] for r in cells]
        avg.append(st.mean(values));error.append(st.stdev(values) if len(values)>1 else 0)
        summary.append(dict(model=model,group=g,valid_blocks=len(values),requests_correct=sum(r['correct'] for r in cells),
                           mean_p50_ms=st.mean(r['p50_ms'] for r in cells),mean_p95_ms=avg[-1],sd_p95_ms=error[-1]))
    ax.bar(np.arange(3)+(i-1)*.24,np.array(avg)/1000,.24,yerr=np.array(error)/1000,capsize=3,label={'Wire':'VMWeave cache off','Auto':'VMWeave auto'}.get(g,g))
ax.set(xticks=range(3),xticklabels=['ResNet18','DenseNet121','EfficientNet-B0'],ylabel='Request latency p95 (s)')
ax.set_title('Low-load TorchServe inference · 3 independent blocks\nBars show mean block p95 ± 1 sample SD')
ax.legend(frameon=False)
fig.savefig(root/'latency.png',dpi=170)
write('summary.csv',summary)
