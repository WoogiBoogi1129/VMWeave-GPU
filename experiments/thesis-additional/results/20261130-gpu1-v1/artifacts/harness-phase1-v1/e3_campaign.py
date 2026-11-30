import json,subprocess,hashlib
from record import ROOT
from vm_lifecycle import start,halt
from quota_session import Session
from quota_pair import pair
p=json.loads((ROOT/'protocol.json').read_text());assert p['frozen'] and p['E3']['frozen']
protocol_hash=hashlib.sha256((ROOT/'protocol.json').read_bytes()).hexdigest()
for block in range(5):
 for name,quota in [('thesis-1130-q-a',1024),('thesis-1130-q-b',4096)]:
  out=ROOT/'raw'/f'main-E3-single-b{block:02d}-{quota}';out.mkdir();c=start(out/'generation',name)
  try:
   s=Session(c,out/'allocation');passed=s.boundary();rc=s.finish();(out/'result.json').write_text(json.dumps({'experiment':'E3','stage':'main','protocol_sha256':protocol_hash,'type':'single','block':block,'quota_mib':quota,'valid':passed and rc==0,'identity':c},indent=2))
  finally:halt(out/'stop',name)
  print('E3_SINGLE_COMPLETE',block,quota,passed,flush=True)
for block in range(5):
 for aq,bq in ([(1024,4096),(4096,1024)] if block%2==0 else [(4096,1024),(1024,4096)]):
  names={1024:'thesis-1130-q-a',4096:'thesis-1130-q-b'};out=ROOT/'raw'/f'main-E3-pair-b{block:02d}-A{aq}-B{bq}';out.mkdir();ca=start(out/'generation-A',names[aq]);cb=None
  try:
   cb=start(out/'generation-B',names[bq]);r=pair(ca,cb,out/'pressure');(out/'result.json').write_text(json.dumps({'experiment':'E3','stage':'main','protocol_sha256':protocol_hash,'type':'pair','block':block,'A_quota_mib':aq,'B_quota_mib':bq,'valid':r['A_boundary_passed'] and r['B_all_correct'],'validation':r,'identity_A':ca,'identity_B':cb},indent=2))
  finally:
   halt(out/'stop-A',names[aq])
   if cb:halt(out/'stop-B',names[bq])
  print('E3_PAIR_COMPLETE',block,aq,bq,r,flush=True)
(ROOT/'analysis/main-E3-execution-complete.json').write_text(json.dumps({'single_cells':10,'pair_cells':10,'requires_analysis':True},indent=2))
