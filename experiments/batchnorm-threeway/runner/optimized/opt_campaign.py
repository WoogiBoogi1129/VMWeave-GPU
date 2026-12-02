import json
from campaign_bn import one
from record import ROOT
spec=json.loads((ROOT/'opt-protocol.json').read_text())
assert spec['blocks']==3 and spec['frozen']
loads={m:[(x['rps'],x['requests']) for x in rates] for m,rates in spec['loads'].items()}
schedule=[(b,g) for b,order in enumerate(spec['group_orders']) for g in order]
for i,(block,group) in enumerate(schedule):
    next_group=next((g for b,g in schedule[i+1:] if g in ('Opt','P0')),None)
    one(group,block,'opt',spec['model_orders'][block],loads,next_opt=next_group=='Opt')
