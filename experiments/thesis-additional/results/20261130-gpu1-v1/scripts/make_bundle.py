"""Build local-only report/raw archives and deterministic SHA256 inventories."""
import pathlib,json,hashlib,tarfile,datetime,re,sys
from record import ROOT
DEST=ROOT.parent/'deliverables'/ROOT.name
refresh_report = sys.argv[1:] == ['--refresh-report']
assert not sys.argv[1:] or refresh_report
previous = json.loads((DEST/'archives.json').read_text()) if refresh_report else None
previous_manifest = json.loads((ROOT/'delivery-manifest.json').read_text()) if refresh_report else None
DEST.mkdir(parents=True,exist_ok=refresh_report)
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
if refresh_report:
 assert [x for x in manifest['files'] if x['archive']=='raw'] == [x for x in previous_manifest['files'] if x['archive']=='raw'], 'Raw inputs changed; full new bundle required'
 oldraw=next(x for x in previous if x['file'].endswith('-raw.tar.gz'))
 assert sha(DEST/oldraw['file'])==oldraw['sha256'], 'Existing raw archive integrity failed'
(ROOT/'delivery-manifest.json').write_text(json.dumps(manifest,indent=2));files.append(ROOT/'delivery-manifest.json')
(ROOT/'checksums.sha256').write_text(''.join(sha(p)+'  '+str(p.relative_to(ROOT))+'\n' for p in sorted(files)));files.append(ROOT/'checksums.sha256')
archives=[]
for label in ['report','raw']:
 if refresh_report and label=='raw':
  archives.append(oldraw);continue
 target=DEST/(ROOT.name+'-'+label+'.tar.gz')
 selected=[p for p in files if (p.is_relative_to(ROOT/'raw'))==(label=='raw')]
 with tarfile.open(target,'w:gz',compresslevel=6) as tar:
  for p in sorted(selected):tar.add(p,arcname=str(pathlib.Path(ROOT.name)/p.relative_to(ROOT)),recursive=False)
 archives.append({'file':target.name,'bytes':target.stat().st_size,'sha256':sha(target),'members':len(selected)})
(DEST/'archives.json').write_text(json.dumps(archives,indent=2));(DEST/'archives.sha256').write_text(''.join(a['sha256']+'  '+a['file']+'\n' for a in archives));print(json.dumps({'directory':str(DEST),'archives':archives},indent=2))
