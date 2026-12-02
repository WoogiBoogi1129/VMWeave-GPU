from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
p=json.loads((ROOT/'artifacts/main-frozen-protocol.json').read_text());checks={}
checks['protocol_unchanged']=h(ROOT/'protocol.json')==h(ROOT/'artifacts/main-frozen-protocol.json')
for n,v in p['hashes'].items():checks[n]=h(ROOT/n)==v
measurement=['campaign_main.py','measure_common.py','vm_lifecycle.py','flyt_pair_lifecycle.py','prepare_flyt_pair_stack.py','prepare_flyt_pair_backend.py','start_flyt_pair.py','reset_f_client.py','stage_generation.py','interference_runner.py','capture_generation.py','record.py']
for n in measurement:checks['scripts/'+n]=h(ROOT/'scripts'/n)==p['script_hashes']['scripts/'+n]
changes=[n for n,v in p['script_hashes'].items() if h(ROOT/n)!=v]
if (ROOT/'artifacts/B-main-frozen-protocol.json').exists():
 b=json.loads((ROOT/'artifacts/B-main-frozen-protocol.json').read_text());checks['B_protocol_unchanged']=h(ROOT/'B-protocol.json')==h(ROOT/'artifacts/B-main-frozen-protocol.json')
 for n,v in b['hashes'].items():checks['B:'+n]=h(ROOT/n)==v
assert all(checks.values()),checks
(ROOT/'analysis/freeze-audit.json').write_text(json.dumps({'status':'PASS','checks':checks,'non_measurement_script_changes_since_freeze':changes,'note':'Report/source-provenance refinements may change postprocessing scripts; measurement executables, protocol and orchestration must remain byte-identical.'},indent=2))
print('PASS frozen protocol/executables/measurement scripts; non-measurement changes:',changes)
