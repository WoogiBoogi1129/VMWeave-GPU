from collections import defaultdict
import csv
import json
from pathlib import Path
import re
import statistics as st
import struct
import sys

root=Path(__file__).resolve().parents[1]
source=Path(sys.argv[1])
profile=Path(sys.argv[2]) if len(sys.argv)>2 else root/'raw/qualification/profile.bin'
events=list(struct.iter_unpack('<QQIIQ',profile.read_bytes()))
names={}
for header in (source/'runtime/shm').rglob('*.h'):
    for name,value in re.findall(r'(?:VMWEAVE_(?:LIB_)?)(\w+)\s*(?:=\s*|\s+)(0x[\da-fA-F]+)', header.read_text()):
        names[int(value,16)]=name
rows=[]
for file in sorted((root/'raw/qualification').glob('*.json')):
    for phase in json.loads(file.read_text()):
        data=defaultdict(list)
        for start,end,api,rc,size in events:
            if phase['begin']<=start<=end<=phase['end']:
                data[api].append((end-start,size))
        stats=[]
        for api,items in data.items():
            durations=[t/1e6 for t,_ in items]
            stats.append(dict(model=file.stem,phase=phase['phase'],api=hex(api),name=names.get(api,''),calls=len(items),total_ms=sum(durations),median_ms=st.median(durations),bytes=sum(n for _,n in items)))
        rows.extend(stats)
        if phase['phase']=='inference':
            print(file.stem,'elapsed ms',round((phase['end']-phase['begin'])/1e6),'in exchanges',round(sum(x['total_ms'] for x in stats)))
            for x in sorted(stats,key=lambda r:-r['total_ms'])[:12]:
                print(x['api'],x['name'],x['calls'],round(x['total_ms'],1), round(x['median_ms'],3))
if rows:
    with (root/'analysis/diagnostic.csv').open('w') as out:
        writer=csv.DictWriter(out,rows[0]);writer.writeheader();writer.writerows(rows)
