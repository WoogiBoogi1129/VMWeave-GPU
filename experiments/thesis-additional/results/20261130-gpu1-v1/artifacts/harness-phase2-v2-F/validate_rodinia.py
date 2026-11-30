import pathlib,json,sys,numpy as np
R=pathlib.Path(__file__).resolve().parents[1];rows=[]
prefix=sys.argv[1] if len(sys.argv)>1 else 'gpu3-native-qualification-';group=sys.argv[2] if len(sys.argv)>2 else 'N'
for name in ['nw','lu','srad','sc']:
 d=R/'raw'/(prefix+name);d=(R/'raw/p0-qualification-sc-retry') if prefix=='p0-qualification-' and name=='sc' else d;out=d/'output-02.bin';info={'workload':name,'group':group,'phase':'qualification','reference':'new CPU/structural validation'}
 if name=='nw':
  a=np.fromfile(out,dtype=np.int32);b=np.fromfile(R/'build/nw-reference.bin',dtype=np.int32);info.update(passed=bool(np.array_equal(a,b)),mismatch_count=int(np.count_nonzero(a!=b)),elements=int(a.size),method='Full dynamic programming matrix reconstructed on CPU, glibc srand(7), BLOSUM62, penalty 10')
 elif name=='lu':
  n=2064;lu=np.fromfile(out,dtype=np.float32).reshape(n,n).astype(np.float64);L=np.tril(lu,-1)+np.eye(n);U=np.triu(lu)
  # Match source: float lambda, float multiply before exp(double), float matrix.
  coeff=(10*np.exp((np.float32(-.001)*np.arange(n,dtype=np.float32)).astype(np.float64))).astype(np.float32)
  a=coeff[np.abs(np.arange(n)[:,None]-np.arange(n)[None,:])].astype(np.float64);err=np.abs(L@U-a);info.update(passed=bool(np.isfinite(lu).all() and err.max()<1e-4),max_absolute_residual=float(err.max()),tolerance=1e-4,method='FP64 CPU reconstruction L@U against freshly reconstructed source Toeplitz input')
 elif name=='srad':
  a=np.fromfile(out,dtype=np.float32);b=np.fromfile(R/'build/srad-reference/output-02.bin',dtype=np.float32);err=np.abs(a-b);info.update(passed=bool(np.isfinite(a).all() and np.allclose(a,b,rtol=1e-5,atol=1e-6)),elements=int(a.size),max_absolute_error=float(err.max()),rtol=1e-5,atol=1e-6,method='Full fresh CPU SRAD implementation output')
 else:
  lines=[s for s in out.read_text().splitlines() if s.strip()];assert len(lines)%3==0
  ids=[int(lines[i]) for i in range(0,len(lines),3)];weights=[float(lines[i+1]) for i in range(0,len(lines),3)];coords=[list(map(float,lines[i+2].split())) for i in range(0,len(lines),3)]
  okay=10<=len(ids)<=20 and len(set(ids))==len(ids) and all(0<=i<65536 for i in ids) and sum(weights)==65536 and all(w>0 for w in weights) and all(len(x)==256 and all(np.isfinite(v) and 0<=v<=1 for v in x) for x in coords)
  reference=R/'build/sc-reference/output.txt';equal=out.read_bytes()==reference.read_bytes();info.update(passed=bool(okay and equal),method='Full output comparison against independently evaluated CPU pgain using FP32 fma, plus structural invariants',centers=len(ids),total_weight=sum(weights),byte_identical_cpu=equal,performance_eligible=bool(okay and equal))
 rows.append(info)
 (d/'validation.json').write_text(json.dumps(info,indent=2))
print(json.dumps(rows,indent=2));(R/('analysis/'+group+'-validation.json')).write_text(json.dumps(rows,indent=2))
