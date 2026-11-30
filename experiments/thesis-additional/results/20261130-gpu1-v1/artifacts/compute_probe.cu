#include <cuda_runtime.h>
#include <cublas_v2.h>
#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cmath>
#include <vector>
#include <ctime>
#define CK(x) do {int e=(int)(x);if(e){fprintf(stderr,"CUDA_FAILURE %s %d\n",#x,e);return 10;}}while(0)
static uint64_t ns(){timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return uint64_t(t.tv_sec)*1000000000+t.tv_nsec;}
int main(int argc,char**argv){if(argc!=4)return 2;int n=atoi(argv[1]);double warm=atof(argv[2]),duration=atof(argv[3]);if(n<32||n>4096||duration<=0||duration>120)return 2;size_t count=size_t(n)*n,bytes=count*4;std::vector<float>a(count),b(count),c(count);for(int j=0;j<n;j++)for(int i=0;i<n;i++){a[size_t(j)*n+i]=float(i%7-3)/8;b[size_t(j)*n+i]=float(j%11-5)/16;}float *da,*db,*dc;CK(cudaMalloc(&da,bytes));CK(cudaMalloc(&db,bytes));CK(cudaMalloc(&dc,bytes));CK(cudaMemcpy(da,a.data(),bytes,cudaMemcpyHostToDevice));CK(cudaMemcpy(db,b.data(),bytes,cudaMemcpyHostToDevice));cublasHandle_t h;CK(cublasCreate(&h));CK(cublasSetMathMode(h,CUBLAS_DEFAULT_MATH));float one=1,zero=0;auto op=[&](){int e=cublasSgemm(h,CUBLAS_OP_N,CUBLAS_OP_N,n,n,n,&one,da,n,db,n,&zero,dc,n);return e?e:int(cudaDeviceSynchronize());};uint64_t t=ns(),iterations=0;do{CK(op());iterations++;}while(ns()-t<warm*1e9);t=ns();iterations=0;do{CK(op());iterations++;}while(ns()-t<duration*1e9);uint64_t end=ns();CK(cudaMemcpy(c.data(),dc,bytes,cudaMemcpyDeviceToHost));CK(cudaDeviceSynchronize());double err=0;for(int j=0;j<n;j++)for(int i=0;i<n;i++){double expected=double(n)*float(i%7-3)/8*float(j%11-5)/16;double d=fabs(c[size_t(j)*n+i]-expected);if(!std::isfinite(d))return 11;if(d>err)err=d;}printf("{\"event\":\"RESULT\",\"kind\":\"SGEMM\",\"n\":%d,\"iterations\":%lu,\"start_ns\":%lu,\"end_ns\":%lu,\"elapsed_ns\":%lu,\"max_abs_error\":%.9g,\"correct\":%s}\n",n,iterations,t,end,end-t,err,err<=1e-4?"true":"false");CK(cublasDestroy(h));CK(cudaFree(da));CK(cudaFree(db));CK(cudaFree(dc));return err<=1e-4?0:11;}
