import ctypes as C, pathlib, json, os
lib=os.environ['SMOKE_INTERCEPTOR'];rt=C.CDLL(lib,mode=C.RTLD_GLOBAL);bl=rt
def ck(r):
 if r:raise RuntimeError('CUDA/cuBLAS status '+str(r))
n=32;count=n*n;A=[float((i%7)-3)/8 for i in range(count)];B=[float((i%11)-5)/16 for i in range(count)]
a=(C.c_float*count)(*A);b=(C.c_float*count)(*B);c=(C.c_float*count)();ptrs=[]
for host in [a,b,c]:
 p=C.c_void_p();ck(rt.cudaMalloc(C.byref(p),C.c_size_t(C.sizeof(host))));ck(rt.cudaMemcpy(p,host,C.c_size_t(C.sizeof(host)),1));ptrs.append(p)
h=C.c_void_p();ck(bl.cublasCreate_v2(C.byref(h)));alpha=C.c_float(1);beta=C.c_float(0)
ck(bl.cublasSgemm_v2(h,0,0,n,n,n,C.byref(alpha),ptrs[0],n,ptrs[1],n,C.byref(beta),ptrs[2],n));ck(rt.cudaDeviceSynchronize());ck(rt.cudaMemcpy(c,ptrs[2],C.c_size_t(C.sizeof(c)),2))
expected=[sum(A[i+k*n]*B[k+j*n] for k in range(n)) for j in range(n) for i in range(n)];err=max(abs(x-y) for x,y in zip(c,expected));assert err<=1e-6,err
ck(bl.cublasDestroy_v2(h))
for p in ptrs:ck(rt.cudaFree(p))
print(json.dumps({'status':'PASS','group':os.environ['GROUP'],'scope':'FP32 SGEMM column-major 32x32 CPU reference','max_absolute_error':err,'tolerance':1e-6,'version_query':'omitted; FLYT cublasGetVersion routes incorrectly; use server library provenance','not_performance_sample':True}))
