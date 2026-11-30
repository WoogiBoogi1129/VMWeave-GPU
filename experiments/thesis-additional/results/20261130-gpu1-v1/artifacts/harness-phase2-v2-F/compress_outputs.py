"""Lossless archival after validation; verify original SHA before deleting only own copy."""
import pathlib,gzip,hashlib,json,sys
from record import ROOT

def compress(folder):
 folder=pathlib.Path(folder).resolve();assert folder.is_relative_to((ROOT/'raw').resolve());assert (folder/'result.json').exists()
 manifest=[]
 for p in sorted(folder.glob('output-*.bin')):
  data=p.read_bytes();digest=hashlib.sha256(data).hexdigest();z=p.with_suffix(p.suffix+'.gz');assert not z.exists()
  with z.open('wb') as f:
   with gzip.GzipFile(filename='',mode='wb',fileobj=f,mtime=0,compresslevel=6) as g:g.write(data)
  assert hashlib.sha256(gzip.decompress(z.read_bytes())).hexdigest()==digest
  manifest.append({'original':p.name,'original_bytes':len(data),'original_sha256':digest,'compressed':z.name,'compressed_bytes':z.stat().st_size,'compressed_sha256':hashlib.sha256(z.read_bytes()).hexdigest(),'verification':'roundtrip SHA256 exact'})
 if manifest:
  (folder/'compression-manifest.json').write_text(json.dumps(manifest,indent=2))
  for item in manifest:(folder/item['original']).unlink()
 return manifest
if __name__=='__main__':
 for folder in sys.argv[1:]:print(folder,len(compress(folder)))
