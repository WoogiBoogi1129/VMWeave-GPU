import pathlib,json,hashlib,gzip,numpy as np
ROOT=pathlib.Path(__file__).resolve().parents[1]
REF=ROOT/'artifacts/cpu-references'
def validate(folder,name,count=3,warmups=2):
 folder=pathlib.Path(folder);rows=[]
 for index in range(count):
  p=folder/f'output-{index:02d}.bin';r={'iteration':index,'warmup':index<warmups,'file':str(p.relative_to(ROOT)),'passed':False}
  if not p.exists() and not p.with_suffix('.bin.gz').exists():r['error']='missing output';rows.append(r);continue
  data=p.read_bytes() if p.exists() else gzip.decompress(p.with_suffix('.bin.gz').read_bytes())
  r['sha256']=hashlib.sha256(data).hexdigest()
  try:
   if name=='nw':
    a=np.frombuffer(data,dtype=np.int32);b=np.fromfile(REF/'nw-reference.bin',dtype=np.int32);r.update(passed=bool(np.array_equal(a,b)),elements=int(a.size),mismatches=int(np.count_nonzero(a!=b)))
   elif name=='lu':
    n=2064;a=np.frombuffer(data,dtype=np.float32).reshape(n,n).astype(np.float64);L=np.tril(a,-1)+np.eye(n);U=np.triu(a);coeff=(10*np.exp((np.float32(-.001)*np.arange(n,dtype=np.float32)).astype(np.float64))).astype(np.float32);original=coeff[np.abs(np.arange(n)[:,None]-np.arange(n)[None,:])].astype(np.float64);error=float(np.abs(L@U-original).max());r.update(passed=bool(np.isfinite(a).all() and error<1e-4),max_absolute_residual=error)
   elif name=='srad':
    a=np.frombuffer(data,dtype=np.float32);b=np.fromfile(REF/'srad-reference/output-02.bin',dtype=np.float32);r.update(passed=bool(np.isfinite(a).all() and np.allclose(a,b,rtol=1e-5,atol=1e-6)),max_absolute_error=float(np.abs(a-b).max()))
   elif name=='sc':
    r.update(passed=data==(REF/'sc-reference/output.txt').read_bytes(),method='Full fresh CPU pgain reference byte comparison')
  except Exception as e:r['error']=str(e)
  rows.append(r)
 result={'workload':name,'all_outputs_correct':all(x['passed'] for x in rows),'outputs':rows};(folder/'validation.json').write_text(json.dumps(result,indent=2));return result
if __name__=='__main__':
 import sys
 result=validate(sys.argv[1],sys.argv[2],int(sys.argv[3]) if len(sys.argv)>3 else 3,int(sys.argv[4]) if len(sys.argv)>4 else 2);print(json.dumps(result));raise SystemExit(0 if result['all_outputs_correct'] else 1)
