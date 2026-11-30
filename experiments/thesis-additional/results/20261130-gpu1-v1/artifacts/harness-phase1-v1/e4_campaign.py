import json,subprocess,sys
from record import ROOT,run
from vm_lifecycle import start,halt
import flyt_pair_lifecycle as flyt
from interference_runner import trial
from capture_generation import capture
stage=sys.argv[1];groups=sys.argv[2:] or ['P0','F-SHM'];blocks=1 if stage=='qualification' else 5
if stage=='main':
 p=json.loads((ROOT/'protocol.json').read_text());assert p['E4']['frozen'];assert set(groups)<=set(p['E4']['groups'])
for block in range(blocks):
 for group in (groups if block%2==0 else list(reversed(groups))):
  out=ROOT/'raw'/f'{stage}-E4-generation-b{block:02d}-{group}';out.mkdir();ca=cb=None
  try:
   if group=='P0':
    ca=start(out/'A','thesis-1130-q-a');cb=start(out/'B','thesis-1130-q-b')
   else:
    ca=flyt.start('a',out/'A');cb=flyt.start('b',out/'B')
   for index,kind in enumerate(['compute','H2D','D2H']):
    configs=['A','B','AB'] if block%2==0 else ['B','A','AB']
    for configuration in configs:
     r=trial(group,block,kind,configuration,ca,cb,stage,duration=5 if stage=='qualification' else 10)
     if stage=='qualification':assert r['valid'],'E4 accuracy qualification failure'
   capture(ca,out/'post-A',group,'thesis-1130-f-backend');capture(cb,out/'post-B',group,'thesis-1130-f-b-backend')
   print('E4_BLOCK_COMPLETE',stage,block,group,flush=True)
  finally:
   if group=='P0':
    if ca:halt(out/'stop-A','thesis-1130-q-a')
    if cb:halt(out/'stop-B','thesis-1130-q-b')
   else:
    # Also stop partially initialized own instances after startup failure.
    flyt.stop('a',out/'stop-A');flyt.stop('b',out/'stop-B')
