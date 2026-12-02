"""Explicitly select accepted A/C and corrected B; preserve excluded original B."""
from pathlib import Path
import json,re,sys,datetime
ROOT=Path(__file__).resolve().parents[1]
def select(ac,b,stage,blocks=10):
 cells=[];excluded=[]
 for prefix in [ac,b]:
  for p in sorted((ROOT/'raw').glob(prefix+'-b*/result.json')):
   d=json.loads(p.read_text())
   if 'kind' not in d or 'size_or_K' not in d:continue
   if (prefix==ac and d['kind']=='B') or (prefix==b and d['kind']!='B'):
    excluded.append(str(p.parent.relative_to(ROOT)));continue
   assert d['valid'],p
   if prefix==b:assert any(e['event']=='MEASUREMENT_STATE_RESET' for e in d['events']),p
   cells.append(str(p.parent.relative_to(ROOT)))
 legacy=[str(p.relative_to(ROOT)) for p in sorted((ROOT/'raw').glob(ac+'-legacy-E4-*/result.json'))]
 assert len(cells)==44*blocks and len(legacy)==4*blocks,(len(cells),len(legacy))
 d={'stage':stage,'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'A_C_stage':ac,'B_stage':b,'cells':cells,'legacy_results':legacy,'excluded_original_B':excluded,'reason':'Original B retained variable warmup sequence in measurement. Corrected B resets state to0 after checking warmup, giving identical measured arguments and output across groups. A/C unchanged. B blocks are a separate paired series; no cross-experiment time ratios.'}
 (ROOT/'analysis'/(stage+'-selection.json')).write_text(json.dumps(d,indent=2));return d
if __name__=='__main__':print('selected',len(select(*sys.argv[1:4])['cells']))
