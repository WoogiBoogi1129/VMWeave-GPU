#!/usr/bin/env python3
import os
os.environ['CUDA_VISIBLE_DEVICES']='GPU-1b4de6a0-88ae-4004-98b9-035906a2473f'
import ctypes as C,json,time
cu=C.CDLL('libcuda.so.1')
def ck(name,*args):
 r=getattr(cu,name)(*args)
 if r:raise RuntimeError(f'{name}: CUDA error {r}')
ck('cuInit',0);n=C.c_int();ck('cuDeviceGetCount',C.byref(n));assert n.value==1,n.value
d=C.c_int();ck('cuDeviceGet',C.byref(d),0)
uid=(C.c_ubyte*16)();ck('cuDeviceGetUuid_v2',C.byref(uid),d);import uuid
assert str(uuid.UUID(bytes=bytes(uid)))=='1b4de6a0-88ae-4004-98b9-035906a2473f'
ctx=C.c_void_p();ck('cuDevicePrimaryCtxRetain',C.byref(ctx),d);ck('cuCtxSetCurrent',ctx)
p=C.c_uint64();ck('cuMemAlloc_v2',C.byref(p),C.c_size_t(4096))
a=(C.c_ubyte*4096)(*[(23+i*17)%256 for i in range(4096)]);b=(C.c_ubyte*4096)()
ck('cuMemcpyHtoD_v2',p,a,C.c_size_t(4096));ck('cuMemcpyDtoH_v2',b,p,C.c_size_t(4096));assert bytes(a)==bytes(b)
ptx=b'.version 7.0\n.target sm_70\n.address_size 64\n.visible .entry write_value(.param .u64 ptr,.param .u32 seed){.reg .u64 %rd;.reg .u32 %r;ld.param.u64 %rd,[ptr];ld.param.u32 %r,[seed];add.u32 %r,%r,19;st.global.u32 [%rd],%r;ret;}'
m=C.c_void_p();f=C.c_void_p();ck('cuModuleLoadData',C.byref(m),C.c_char_p(ptx));ck('cuModuleGetFunction',C.byref(f),m,C.c_char_p(b'write_value'))
t=time.monotonic_ns()
for i in range(100):
 seed=C.c_uint32(i+23);args=(C.c_void_p*2)(C.addressof(p),C.addressof(seed));ck('cuLaunchKernel',f,1,1,1,1,1,1,0,None,args,None);ck('cuCtxSynchronize');val=C.c_uint32();ck('cuMemcpyDtoH_v2',C.byref(val),p,C.c_size_t(4));assert val.value==i+42
elapsed=time.monotonic_ns()-t
ck('cuModuleUnload',m);ck('cuMemFree_v2',p);ck('cuDevicePrimaryCtxRelease_v2',d)
print(json.dumps({'status':'PASS','group':'N','stage':'correctness_only','copy_bytes':4096,'kernel_repeats':100,'gpu_uuid':os.environ['CUDA_VISIBLE_DEVICES'],'elapsed_ns_including_python_and_validation':elapsed,'not_performance_sample':True}))
