"""Independent identity, sample-count and same-binary audit; no inferred completion."""
import pathlib,json,hashlib
R=pathlib.Path(__file__).resolve().parents[1];checks=[]
def add(name,ok,evidence):checks.append({'check':name,'passed':bool(ok),'evidence':evidence})
p=json.loads((R/'protocol.json').read_text())
for group,key in [('P0','worker_uid'),('F-SHM','backend_uid')]:
 files=sorted((R/'raw').glob('main-generation-b??-'+group+'/identity.json'));ids=[json.loads(f.read_text())[key] for f in files];vmis=[json.loads(f.read_text())['vmi_uid'] for f in files];add(group+' fresh independent generations',len(files)==10 and len(set(ids))==10 and len(set(vmis))==10,[str(f.relative_to(R)) for f in files])
for w in ['nw','lu','srad','sc']:
 files=sorted((R/'raw').glob('main-E1-*-'+w+'/result.json'));rows=[json.loads(f.read_text()) for f in files];warm=p['phase1']['E1']['warmups_by_workload'][w]
 add('E1 '+w+' coverage and fixed warmup',len(rows)==30 and all(len(x['samples'])==warm+1 and sum(not v['warmup'] for v in x['samples'])==1 for x in rows),[str(f.relative_to(R)) for f in files])
 add('E1 '+w+' common executable',len({x['binary_sha256'] for x in rows})==1,[x['binary_sha256'] for x in rows])
f=R/p['artifact_manifest_snapshot'];add('frozen artifact manifest hash',hashlib.sha256(f.read_bytes()).hexdigest()==p['artifact_manifest_sha256'],str(f.relative_to(R)))
for mode in ['normal','active']:
 dirs=sorted((R/'raw').glob('main-E5a-'+mode+'-*'));add('E5a '+mode+' five source records',len(dirs)==5,[str(f.relative_to(R)) for f in dirs])
rows=json.loads((R/'analysis/cell-inventory.json').read_text());missing=[x for x in rows if x['in_frozen_scope'] and x['status']=='unperformed'];add('no unexplained frozen cells missing',not missing,missing)
(R/'analysis/main-audit.json').write_text(json.dumps({'checks':checks,'all_passed':all(x['passed'] for x in checks),'scope':'Audits identity/design/counts; see validation and failure ledgers for scientific validity of each cell.'},indent=2));print(json.dumps({'passed':sum(x['passed'] for x in checks),'total':len(checks)}))
