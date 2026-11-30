"""Build local-only report/raw archives and deterministic SHA256 inventories."""
import pathlib,json,hashlib,tarfile,datetime,re
from record import ROOT
DEST=ROOT.parent/'deliverables'/ROOT.name
DEST.mkdir(parents=True,exist_ok=False)
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
 return h.hexdigest()
include=['README.txt','STATUS.json','environment.json','artifacts.json','protocol.json','scripts','artifacts','analysis','figures','tables','thesis_handoff','raw'];files=[]
for name in include:
 p=ROOT/name
 files.extend([p] if p.is_file() else [x for x in p.rglob('*') if x.is_file() and '__pycache__' not in x.parts])
# Refuse known credential payloads. Paths, public keys, schema field names and ephemeral-secret generation code are not credentials.
findings=[]
patterns=[re.compile(rb'-----BEGIN (?:OPENSSH |RSA |EC )?PRIVATE KEY-----'),re.compile(rb'(?m)^\s*(?:client-key-data|token):\s*[A-Za-z0-9+/_.=-]{30,}'),re.compile(rb'(?i)authorization:\s*bearer\s+[A-Za-z0-9._-]{30,}')]
for p in files:
 if p.suffix in ['.bin','.gz','.npy','.u64','.png','.pdf','.so']:continue
 if p.stat().st_size>64*1024*1024:continue
 data=p.read_bytes()
 if any(pattern.search(data) for pattern in patterns):findings.append(str(p.relative_to(ROOT)))
assert not findings,'Potential credential payloads require restricted-original handling: '+str(findings)
manifest={'created_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'campaign':ROOT.name,'files':[{'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p),'archive':'raw' if p.is_relative_to(ROOT/'raw') else 'report'} for p in sorted(files)],'excluded':['build directory, VM disks, container images, model weights/archive, external private key/known-hosts directory'],'privacy_scan':'No known private-key, kubeconfig key/token or Authorization Bearer payload matched; human review also required.'}
(ROOT/'delivery-manifest.json').write_text(json.dumps(manifest,indent=2));files.append(ROOT/'delivery-manifest.json')
(ROOT/'checksums.sha256').write_text(''.join(sha(p)+'  '+str(p.relative_to(ROOT))+'\n' for p in sorted(files)));files.append(ROOT/'checksums.sha256')
archives=[]
for label in ['report','raw']:
 target=DEST/(ROOT.name+'-'+label+'.tar.gz')
 selected=[p for p in files if (p.is_relative_to(ROOT/'raw'))==(label=='raw')]
 with tarfile.open(target,'w:gz',compresslevel=6) as tar:
  for p in sorted(selected):tar.add(p,arcname=str(pathlib.Path(ROOT.name)/p.relative_to(ROOT)),recursive=False)
 archives.append({'file':target.name,'bytes':target.stat().st_size,'sha256':sha(target),'members':len(selected)})
(DEST/'archives.json').write_text(json.dumps(archives,indent=2));(DEST/'archives.sha256').write_text(''.join(a['sha256']+'  '+a['file']+'\n' for a in archives));print(json.dumps({'directory':str(DEST),'archives':archives},indent=2))
