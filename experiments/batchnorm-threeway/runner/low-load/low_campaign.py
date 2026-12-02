"""Run the predeclared three balanced low-load blocks."""
import json
from campaign_bn import one
from record import ROOT

def main():
    spec=json.loads((ROOT/'low-protocol.json').read_text())
    assert spec['stage']=='low' and spec['blocks']==3 and spec['frozen']
    loads={m:[(x['rps'],x['requests']) for x in rows] for m,rows in spec['loads'].items()}
    for b in range(3):
        for group in spec['group_orders'][b]:
            one(group,b,'low',spec['model_orders'][b],loads)

if __name__=='__main__':
    main()
