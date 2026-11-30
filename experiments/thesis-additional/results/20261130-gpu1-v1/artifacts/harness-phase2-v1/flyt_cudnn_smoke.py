import ctypes as C,json,sys
lib=C.CDLL('/tmp/flyt-test/cricket-client.so',mode=C.RTLD_GLOBAL)
lib.cudaSetDevice.argtypes=[C.c_int];lib.cudaSetDevice.restype=C.c_int
lib.cudnnCreate.argtypes=[C.POINTER(C.c_void_p)];lib.cudnnCreate.restype=C.c_int
lib.cudnnSetStream.argtypes=[C.c_void_p,C.c_void_p];lib.cudnnSetStream.restype=C.c_int
lib.cudnnDestroy.argtypes=[C.c_void_p];lib.cudnnDestroy.restype=C.c_int
r={};r['cudaSetDevice']=lib.cudaSetDevice(0);h=C.c_void_p();r['cudnnCreate']=lib.cudnnCreate(C.byref(h));r['handle']=h.value;r['cudnnSetStream_default']=lib.cudnnSetStream(h,None);r['cudnnDestroy']=lib.cudnnDestroy(h);r['passed']=all(r[x]==0 for x in ['cudaSetDevice','cudnnCreate','cudnnSetStream_default','cudnnDestroy']);print(json.dumps(r),flush=True);sys.exit(0 if r['passed'] else 10)
