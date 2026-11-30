"""Independent identity, sample-count and same-binary audit; no inferred completion."""
import pathlib,json,hashlib
R=pathlib.Path(__file__).resolve().parents[1];checks=[]
def add(name,ok,evidence):checks.append({'check':name,'passed':bool(ok),'evidence':evidence})
p=json.loads((R/'protocol.json').read_text())
phase1_hash=hashlib.sha256((R/'artifacts/protocol-phase1-v1.json').read_bytes()).hexdigest()
completions=sorted((R/'raw').glob('main-generation-b??-*/group-complete.json'))
add('thirty phase1 groups retain frozen protocol hash',len(completions)==30 and all(json.loads(f.read_text()).get('protocol_sha256')==phase1_hash for f in completions),[str(f.relative_to(R)) for f in completions])
integrity=json.loads((R/'analysis/running-phase1-script-integrity.json').read_text())
add('phase1 and E3 measurement scripts match frozen snapshot',all((R/'scripts'/x['file']).read_bytes()==(R/'artifacts/harness-phase1-v1'/x['file']).read_bytes() for x in integrity['files']),[x['file'] for x in integrity['files']])
for group,key in [('P0','worker_uid'),('F-SHM','backend_uid')]:
 files=sorted((R/'raw').glob('main-generation-b??-'+group+'/identity.json'));ids=[json.loads(f.read_text())[key] for f in files];vmis=[json.loads(f.read_text())['vmi_uid'] for f in files];add(group+' fresh independent generations',len(files)==10 and len(set(ids))==10 and len(set(vmis))==10,[str(f.relative_to(R)) for f in files])
for w in ['nw','lu','srad','sc']:
 files=sorted((R/'raw').glob('main-E1-*-'+w+'/result.json'));rows=[json.loads(f.read_text()) for f in files];warm=p['phase1']['E1']['warmups_by_workload'][w]
 add('E1 '+w+' coverage and fixed warmup',len(rows)==30 and all(len(x['samples'])==warm+1 and sum(not v['warmup'] for v in x['samples'])==1 for x in rows),[str(f.relative_to(R)) for f in files])
 add('E1 '+w+' common executable',len({x['binary_sha256'] for x in rows})==1,[x['binary_sha256'] for x in rows])
f=R/p['artifact_manifest_snapshot'];add('frozen artifact manifest hash',hashlib.sha256(f.read_bytes()).hexdigest()==p['artifact_manifest_sha256'],str(f.relative_to(R)))
e3files=sorted((R/'raw').glob('main-E3-*/result.json'));e3identities=[]
for f in e3files:
 x=json.loads(f.read_text())
 e3identities.extend([x['identity']] if x['type']=='single' else [x['identity_A'],x['identity_B']])
add('E3 thirty fresh Worker and VMI generations',len(e3identities)==30 and len({x['worker_uid'] for x in e3identities})==30 and len({x['vmi_uid'] for x in e3identities})==30,[str(f.relative_to(R)) for f in e3files])
for group in p['E4'].get('groups',[]) if p['E4'].get('frozen') else []:
 files=sorted((R/'raw').glob('main-E4-generation-b??-'+group+'/*/identity.json'));identities=[json.loads(f.read_text()) for f in files];key='worker_uid' if group=='P0' else 'backend_uid'
 add('E4 '+group+' five fresh pairs',len(identities)==10 and len({x[key] for x in identities})==10 and len({x['vmi_uid'] for x in identities})==10,[str(f.relative_to(R)) for f in files])
for mode in ['normal','active']:
 dirs=sorted((R/'raw').glob('main-E5a-'+mode+'-*'));add('E5a '+mode+' five source records',len(dirs)==5,[str(f.relative_to(R)) for f in dirs])
rows=json.loads((R/'analysis/cell-inventory.json').read_text());missing=[x for x in rows if x['in_frozen_scope'] and x['status']=='unperformed'];add('no unexplained frozen cells missing',not missing,missing)
(R/'analysis/main-audit.json').write_text(json.dumps({'checks':checks,'all_passed':all(x['passed'] for x in checks),'scope':'Audits identity/design/counts; see validation and failure ledgers for scientific validity of each cell.'},indent=2));print(json.dumps({'passed':sum(x['passed'] for x in checks),'total':len(checks)}))
