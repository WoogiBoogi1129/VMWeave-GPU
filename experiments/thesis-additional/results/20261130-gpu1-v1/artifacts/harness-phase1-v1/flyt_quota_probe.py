import ctypes as C,json,time,os
lib=C.CDLL('/tmp/flyt-test/cricket-client.so',mode=C.RTLD_GLOBAL)
def info(label,rc=None,n=None):
 f=C.c_size_t();t=C.c_size_t();e=lib.cudaMemGetInfo(C.byref(f),C.byref(t));print(json.dumps({'label':label,'rc':rc,'bytes':n,'info_rc':e,'free':f.value,'total':t.value,'monotonic_ns':time.monotonic_ns()}),flush=True)
info('initial')
for n in [16*1048576,8192*1048576+1048576,16*1048576]:
 p=C.c_void_p();rc=lib.cudaMalloc(C.byref(p),C.c_size_t(n));info('allocation',rc,n)
 if rc==0:
  rc=lib.cudaMemset(p,0x5a,C.c_size_t(n));lib.cudaDeviceSynchronize();buf=(C.c_ubyte*32)();copy=lib.cudaMemcpy(buf,p,32,2);print(json.dumps({'label':'verify_head','memset_rc':rc,'copy_rc':copy,'correct':all(x==0x5a for x in buf)}),flush=True);info('free',lib.cudaFree(p),n)
