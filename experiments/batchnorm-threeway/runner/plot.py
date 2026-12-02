"""Render latency and success fraction by model and offered load from verified blocks."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('result', type=Path)
arg = parser.parse_args()
with (arg.result/'tables/blocks.csv').open() as f:
    blocks = list(csv.DictReader(f))
fig, ax = plt.subplots(2, 3, figsize=(11, 6), sharex=True, sharey='row')
groups = [('N', 'Native', '#595c65'), ('F-SHM', 'FLYT SHM', '#16776a'), ('P0', 'VMWeave P0', '#ba581b')]
for i, (model, title) in enumerate([('resnet18','ResNet18'),('densenet121','DenseNet121'),
                                    ('efficientnet_b0','EfficientNet-B0')]):
    ax[0,i].set_title(title)
    for j,(group,label,color) in enumerate(groups):
        for k,rate in enumerate((.5, 2.)):
            rows = [r for r in blocks if r['group']==group and r['model']==model and float(r['rate_rps'])==rate]
            if not rows:
                continue
            x=k+(j-1)*.18
            for a, values in zip(ax[:,i], (
                [float(r['p95_ms']) for r in rows if r['p95_ms']],
                [int(r['correct'])/int(r['requests']) for r in rows],
            )):
                if not values:
                    continue
                a.scatter(np.linspace(x-.045,x+.045,len(values)),values,marker='o',s=10,color=color,alpha=.45)
                a.scatter(x,np.mean(values),s=60,marker='_',color=color)
    for a in ax[:,i]:
        a.grid(axis='y',alpha=.2)
    ax[1,i].set_xticks([0,1],['0.5','2.0'])
    ax[1,i].set_xlabel('Offered requests/s')
ax[0,0].set_ylabel('Correct-response p95 (ms)')
ax[0,0].set_yscale('log')
ax[1,0].set_ylabel('Correct responses / offered')
ax[1,0].set_ylim(-.05,1.05)
ax[1,0].yaxis.set_major_formatter(PercentFormatter(1))
handles=[plt.Line2D([],[],marker='o',linestyle='',color=c,label=label) for _,label,c in groups]
fig.legend(handles=handles,loc='upper center',ncol=3,frameon=False)
n=len(set(r['block'] for r in blocks))
fig.text(.5,.015,f'Dots show individual blocks (up to {n} per condition). Bars show the arithmetic mean. Latency excludes failed responses.',ha='center',fontsize=9)
fig.tight_layout(rect=(0,.05,1,.93))
fig.savefig(arg.result/'comparison.png',dpi=160)
