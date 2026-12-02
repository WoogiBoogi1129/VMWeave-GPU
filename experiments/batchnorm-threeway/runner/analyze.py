"""Recheck every response against the original CPU tensor and summarize paired E2 blocks."""
import argparse
import csv
import gzip
import json
from pathlib import Path

import numpy as np

MODELS = ('resnet18','densenet121','efficientnet_b0')
GROUPS = ('N','F-SHM','P0')

def write_csv(path, rows):
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

def read_lines(path):
    with gzip.open(path,'rt') as f:
        return [json.loads(line) for line in f]

def correct(row, model, reference):
    if row.get('status') != 200:
        return False
    body=row['response']
    logits=np.asarray(body['logits'],dtype=np.float64)
    return (body['device']=='cuda:0' and body['model']==model and logits.shape==(1000,)
            and bool(np.allclose(logits,reference,atol=1e-4,rtol=1e-4)))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    exp=Path(__file__).resolve().parents[1]
    parser.add_argument('--raw',type=Path,default=exp/'results/20261202/raw')
    parser.add_argument('--out',type=Path,default=exp/'results/20261202/tables')
    parser.add_argument('--refs',type=Path,default=exp.parent/'thesis-additional/results/20261130-gpu1-v1/raw')
    parser.add_argument('--stage',choices=['pilot','main','low','opt'],default='main')
    args=parser.parse_args()
    groups=('F-SHM','P0','Opt') if args.stage=='opt' else GROUPS
    pairs=[('Opt','F-SHM'),('Opt','P0'),('P0','F-SHM')] if args.stage=='opt' else [('F-SHM','N'),('P0','N'),('P0','F-SHM')]
    args.out.mkdir(parents=True,exist_ok=True)
    refs={m:np.load(args.refs/('gpu3-native-model-'+m)/'cpu.npy').reshape(1000) for m in MODELS}
    blocks=[]
    serial={}
    for file in sorted(args.raw.glob(args.stage+'-E2-*/load-*/requests.jsonl.gz')):
        generation=file.parents[1].name
        stage,_,b,tail=generation.split('-',3)
        model=next(m for m in MODELS if tail.endswith('-'+m))
        group=tail[:-len(model)-1]
        rate=float(file.parent.name[5:])
        rows=read_lines(file)
        assert group in groups and [r['request_id'] for r in rows]==list(range(len(rows)))
        assert all(r['end_ns']-r['start_ns']==r['latency_ns'] for r in rows)
        load_ctx=json.loads((file.parent/'context.json').read_text())
        assert len(rows)==load_ctx['offered_requests'] and rate==load_ctx['offered_rate_rps']
        warmup=read_lines(file.parents[1]/'warmup.jsonl.gz')
        assert len(warmup)>=10 and all(correct(r,model,refs[model]) for r in warmup)
        if generation not in serial:
            assert all(r['warmup'] for r in warmup)
            assert all(a['end_ns']<=b['start_ns'] for a,b in zip(warmup,warmup[1:]))
            serial[generation]=dict(block=int(b[1:]),model=model,group=group,requests=len(warmup),
                                    median_ms=float(np.median([r['latency_ns']/1e6 for r in warmup])))
        good=[r for r in rows if correct(r,model,refs[model])]
        recorded=json.loads((file.parent/'validation.json').read_text())
        assert len(good)==recorded['success_correct'] and len(rows)==recorded['requests']
        errors=sum(r.get('status')!=200 for r in rows)
        timeouts=sum('timed out' in str(r.get('error','')).lower() for r in rows)
        wrong=len(rows)-len(good)-errors
        lat=[r['latency_ns']/1e6 for r in good]
        span=(max(r['end_ns'] for r in rows)-min(r['start_ns'] for r in rows))/1e9
        blocks.append(dict(block=int(b[1:]),model=model,group=group,rate_rps=rate,
                           requests=len(rows),correct=len(good),http_errors=errors,client_timeouts=timeouts,incorrect=wrong,
                           throughput_rps=len(good)/span,p95_ms=float(np.quantile(lat,.95)) if lat else None,
                           p99_ms=float(np.quantile(lat,.99)) if lat else None,
                           max_dispatch_lateness_ms=max(r['dispatch_lateness_ns'] for r in rows)/1e6))
        if args.stage in ('low','opt'):
            ordered=sorted(rows,key=lambda r:r['start_ns'])
            overlap=0
            previous_end=0
            for r in ordered:
                overlap+=r['start_ns']<previous_end
                previous_end=max(previous_end,r['end_ns'])
            elapsed=(ordered[-1]['start_ns']-ordered[0]['start_ns'])/1e9
            blocks[-1].update(p50_ms=float(np.median(lat)) if lat else None,
                              overlap_requests=overlap,actual_dispatch_rps=(len(rows)-1)/elapsed)
    if not blocks:
        parser.error('no request data')
    write_csv(args.out/'blocks.csv',blocks)
    write_csv(args.out/'serial-warmup.csv',list(serial.values()))
    summary=[]
    ratios=[]
    for model in MODELS:
        for rate in sorted({r['rate_rps'] for r in blocks if r['model']==model}):
            bygroup={}
            for group in groups:
                entries=[x for x in blocks if (x['model'],x['group'],x['rate_rps'])==(model,group,rate)]
                bygroup[group]={x['block']:x for x in entries}
                if not entries:continue
                entry=dict(model=model,rate_rps=rate,group=group,blocks=len(entries))
                for key in ('requests','correct','http_errors','client_timeouts','incorrect'):
                    entry[key]=sum(x[key] for x in entries)
                for key in ('throughput_rps','p95_ms','p99_ms'):
                    values=[x[key] for x in entries if x[key] is not None]
                    entry[key+'_mean']=float(np.mean(values)) if values else None
                    entry[key+'_sd']=float(np.std(values,ddof=1)) if len(values)>1 else None
                if args.stage in ('low','opt'):
                    medians=[x['p50_ms'] for x in entries if x['p50_ms'] is not None]
                    entry.update(p50_ms_mean=float(np.mean(medians)) if medians else None,
                                 p50_ms_sd=float(np.std(medians,ddof=1)) if len(medians)>1 else None,
                                 overlap_requests=sum(x['overlap_requests'] for x in entries),
                                 actual_dispatch_rps_mean=float(np.mean([x['actual_dispatch_rps'] for x in entries])))
                summary.append(entry)
            for numerator,denominator in pairs:
                for b in sorted(bygroup[numerator].keys() & bygroup[denominator].keys()):
                    x,y=bygroup[numerator][b],bygroup[denominator][b]
                    complete=all(a['requests']==a['correct'] for a in (x,y))
                    ratios.append(dict(model=model,rate_rps=rate,block=b,numerator=numerator,
                             denominator=denominator,all_correct=complete,
                             p95_ratio=x['p95_ms']/y['p95_ms'] if complete else None,
                             throughput_ratio=x['throughput_rps']/y['throughput_rps'] if y['throughput_rps'] else None))
    write_csv(args.out/'summary.csv',summary)
    if ratios:write_csv(args.out/'paired-ratios.csv',ratios)
    print(f'{len(blocks)} cells, {sum(x["correct"] for x in blocks)}/{sum(x["requests"] for x in blocks)} correct')

if __name__=='__main__':
    main()
