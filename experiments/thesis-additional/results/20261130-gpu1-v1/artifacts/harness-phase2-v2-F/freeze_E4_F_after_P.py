"""Add separately qualified F E4 scope without retroactively changing P freeze."""
import json,hashlib,datetime,shutil
from record import ROOT
p=json.loads((ROOT/'protocol.json').read_text());assert p['version']=='phase2-v1' and p['E4']['groups']==['P0']
assert (ROOT/'analysis/E4-P0-execution-complete.json').exists()
files=sorted((ROOT/'raw').glob('qualification-E4-b00-F-SHM-*/result.json'));assert len(files)==9
records=[json.loads(f.read_text()) for f in files];assert all(x['valid'] for x in records)
assert all(x['gpu_clock_overlap_s']>0 for x in records if x['configuration']=='AB')
assert all(x['probe_sha256']==p['E4']['probe_sha256'] for x in records)
assert not list((ROOT/'raw').glob('main-E4-b*-F-SHM-*'))
p['version']='phase2-v2-F';now=datetime.datetime.now(datetime.timezone.utc).isoformat();p['E4']['groups']=['P0','F-SHM'];p['E4']['excluded_groups']=[];p['E4']['planned_cells']=90;p['E4']['qualification']['F-SHM']=[str(f.relative_to(ROOT)) for f in files]
p['E4']['F_scope_frozen_utc']=now;p['E4']['P_scope_frozen_protocol']='artifacts/protocol-phase2-v1.json';p['E4']['F_offline_dependency_manifest']='artifacts/flyt-offline-dependencies-v2.json'
p['E4']['actual_cross_group_sequence']='All five P0 blocks first, then five F-SHM blocks after separate qualification; each group alternates solo A/B order by block. F/P are not temporally interleaved or paired simultaneous trials.'
p['E4']['comparison_limit']='Within each group, compare each VM concurrent/solo in the same fresh-pair block. Cross-group retention comparisons are descriptive and may include time-varying shared-host effects.'
snapshot=ROOT/'artifacts/harness-phase2-v2-F';snapshot.mkdir()
for f in (ROOT/'scripts').iterdir():
 if f.is_file():shutil.copy2(f,snapshot/f.name)
p['E4']['F_harness_snapshot']=str(snapshot.relative_to(ROOT));p['history'].append({'at':now,'change':'F E4 scope added only after fresh valid qualification; completed P0 protocol/results retained. Network lookup data added to offline dependencies; selected FLYT executables and common probe unchanged.'})
(ROOT/'protocol.json').write_text(json.dumps(p,indent=2));shutil.copy2(ROOT/'protocol.json',ROOT/'artifacts/protocol-phase2-v2-F.json');print('F E4 scope frozen independently after P completion')
