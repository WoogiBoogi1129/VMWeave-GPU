/* Extends prior E5b order-sensitive probe and E4 pageable-copy timing. No runtime changes. */
#define _GNU_SOURCE
#include <cuda.h>
#include <cuda_runtime_api.h>
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <inttypes.h>
#define CK(x) do{int _e=(int)(x);if(_e){fprintf(stderr,"CUDA_FAILURE %s=%d\n",#x,_e);exit(10);}}while(0)
#define LOAD(name) do{*(void**)(&p_##name)=dlsym(lib,#name);if(!p_##name){fprintf(stderr,"MISSING_SYMBOL %s %s\n",#name,dlerror());return 8;}}while(0)
static cudaError_t (*p_cudaGetDeviceCount)(int*),(*p_cudaSetDevice)(int),(*p_cudaMalloc)(void**,size_t),(*p_cudaFree)(void*),(*p_cudaMemcpy)(void*,const void*,size_t,enum cudaMemcpyKind),(*p_cudaDeviceSynchronize)(void);
static CUresult (*p_cuModuleLoad)(CUmodule*,const char*),(*p_cuModuleLoadData)(CUmodule*,const void*),(*p_cuModuleGetFunction)(CUfunction*,CUmodule,const char*),(*p_cuModuleUnload)(CUmodule),(*p_cuLaunchKernel)(CUfunction,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,CUstream,void**,void**);
static uint64_t ns(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000ull+t.tv_nsec;}
static int cmp64(const void*a,const void*b){uint64_t x=*(const uint64_t*)a,y=*(const uint64_t*)b;return x>y?1:x<y?-1:0;}
static void write_samples(const char*folder,const char*name,uint64_t*v,size_t n){char p[1024];snprintf(p,sizeof(p),"%s/%s.u64",folder,name);FILE*f=fopen(p,"wb");if(!f||fwrite(v,8,n,f)!=n)exit(7);fclose(f);}
int main(int argc,char**argv){
 /* library group A|B|H2D|D2H size_or_K iterations warm_seconds module out_dir */
 if(argc!=10)return 2;setvbuf(stdout,NULL,_IOLBF,0);
 const char*group=argv[2],*kind=argv[3];size_t size=strtoull(argv[4],0,10),n=strtoull(argv[5],0,10);double warm=atof(argv[6]);const char*modulefile=argv[7],*out=argv[8];unsigned seed=(unsigned)strtoul(argv[9],0,10);
 int A=!strcmp(kind,"A"),B=!strcmp(kind,"B"),H=!strcmp(kind,"H2D");if((!A&&!B&&!H&&strcmp(kind,"D2H"))||n<1||n>5000000||size>67108864||warm<0||warm>10)return 2;
 void*lib=dlopen(argv[1],RTLD_NOW|RTLD_GLOBAL);if(!lib){fprintf(stderr,"DLOPEN %s\n",dlerror());return 8;}
 LOAD(cudaGetDeviceCount);LOAD(cudaSetDevice);LOAD(cudaMalloc);LOAD(cudaFree);LOAD(cudaMemcpy);LOAD(cudaDeviceSynchronize);
 if(B){if(!strcmp(group,"F-SHM")){LOAD(cuModuleLoad);}else{LOAD(cuModuleLoadData);}LOAD(cuModuleGetFunction);LOAD(cuModuleUnload);LOAD(cuLaunchKernel);}
 if(!strcmp(group,"F-SHM")){int *st=dlsym(lib,"socktype"),*local=dlsym(lib,"connection_is_local"),*global=dlsym(lib,"shm_enabled");void **ctx=dlsym(lib,"ivshmem_ctx");int enabled=ctx&&*ctx?*(unsigned char*)*ctx:0;printf("{\"event\":\"FLYT_TRANSPORT\",\"socktype\":%d,\"connection_is_local\":%d,\"global_shm_enabled\":%d,\"ivshmem_context_enabled\":%d}\n",st?*st:-1,local?*local:-1,global?*global:-1,enabled);if(!st||*st!=1||!local||*local!=0||enabled!=1)return 9;}
 void(*cache_stats)(uint64_t*)=dlsym(lib,"vmweave_broker_cache_stats");int*api_cnt=dlsym(lib,"api_call_cnt");
 uint64_t*ticks=calloc(n,8),*submit=calloc(n,8),*noop=calloc(10000,8);if(!ticks||!submit||!noop)return 3;
 volatile unsigned sink=0;for(int i=0;i<10000;i++){uint64_t a=ns();__asm__ volatile("" ::: "memory");sink++;noop[i]=ns()-a;}write_samples(out,"timer-loop",noop,10000);qsort(noop,10000,8,cmp64);
 printf("{\"event\":\"TIMER\",\"min_ns\":%"PRIu64",\"median_ns\":%"PRIu64",\"p95_ns\":%"PRIu64",\"iterations\":10000,\"sink\":%u}\n",noop[0],noop[5000],noop[9500],sink);free(noop);
 int count=-1;CK(p_cudaGetDeviceCount(&count));if(count!=1)return 11;CK(p_cudaSetDevice(0));
 size_t bytes=A?8:B?8:size;void*dev=NULL;CK(p_cudaMalloc(&dev,bytes));
 unsigned char *input=malloc(bytes),*output=malloc(bytes);if(!input||!output)return 3;
 /* E4's pageable pattern, for every transfer size. */
 for(size_t i=0;i<bytes/4;i++){float v=(float)((int)((i%4096)%7)-3)/8;memcpy(input+i*4,&v,4);}memset(output,0,bytes);
 uint32_t sequence=0,expected_hash=0,zero[2]={0,0};uint64_t logical_launches=0;CUmodule mod=NULL;CUfunction fn=NULL;CUdeviceptr stateptr=(CUdeviceptr)(uintptr_t)dev;
 if(B){
  CK(p_cudaMemcpy(dev,zero,8,cudaMemcpyHostToDevice));
  if(!strcmp(group,"F-SHM")){CK(p_cuModuleLoad(&mod,modulefile));}
  else{FILE*f=fopen(modulefile,"rb");if(!f)return 5;fseek(f,0,SEEK_END);long len=ftell(f);rewind(f);void*code=calloc(len+1,1);if(fread(code,1,len,f)!=(size_t)len)return 5;fclose(f);CK(p_cuModuleLoadData(&mod,code));free(code);}
  CK(p_cuModuleGetFunction(&fn,mod,"comm_sequence"));
  if(strcmp(group,"F-SHM")){int(*abi)(CUfunction,unsigned,const unsigned char*,const unsigned char*)=dlsym(lib,"vmweaveRegisterKernelABI");if(!abi)return 8;const unsigned char sizes[]={8,4},ptr[]={1,0};CK(abi(fn,2,sizes,ptr));}
 }else{CK(p_cudaMemcpy(dev,input,bytes,cudaMemcpyHostToDevice));}
 CK(p_cudaDeviceSynchronize());
 uint64_t before[6]={0},after[6]={0},total_start=0,total_end=0,warm_ops=0;int f_before=0,f_after=0;
 for(int phase=0;phase<2;phase++){
  if(phase && B){
   uint32_t checked[2];CK(p_cudaMemcpy(checked,dev,8,cudaMemcpyDeviceToHost));CK(p_cudaDeviceSynchronize());
   if(checked[0]!=expected_hash||checked[1]!=sequence){fprintf(stderr,"INCORRECT warmup kernel state\n");return 11;}
   printf("{\"event\":\"WARMUP_STATE_CHECK\",\"hash\":%u,\"sequence\":%u}\n",checked[0],checked[1]);
   CK(p_cudaMemcpy(dev,zero,8,cudaMemcpyHostToDevice));CK(p_cudaDeviceSynchronize());
   sequence=0;expected_hash=0;
   printf("{\"event\":\"MEASUREMENT_STATE_RESET\",\"hash\":0,\"sequence\":0}\n");
  }
  if(phase){if(cache_stats)cache_stats(before);if(api_cnt)f_before=*api_cnt;total_start=ns();printf("{\"event\":\"MEASURE_BEGIN\",\"kind\":\"%s\",\"operations\":%zu}\n",kind,n);total_start=ns();}
  uint64_t w0=ns();size_t j=0;
  do{
   uint32_t start_sequence=sequence;int error=0;uint64_t begin=ns(),mid;
   if(A){count=-1;error=p_cudaGetDeviceCount(&count);mid=ns();}
   else if(B){for(size_t k=0;k<size;k++){sequence++;void*args[]={&stateptr,&sequence};error=p_cuLaunchKernel(fn,1,1,1,1,1,1,0,0,args,0);if(error)break;}mid=ns();if(!error)error=p_cudaDeviceSynchronize();}
   else{error=H?p_cudaMemcpy(dev,input,bytes,cudaMemcpyHostToDevice):p_cudaMemcpy(output,dev,bytes,cudaMemcpyDeviceToHost);mid=ns();if(!error)error=p_cudaDeviceSynchronize();}
   uint64_t end=A?mid:ns();CK(error);if(A&&count!=1){fprintf(stderr,"INCORRECT device_count=%d\n",count);return 11;}
   if(phase){ticks[j]=end-begin;submit[j]=mid-begin;}
   if(B){for(uint32_t s=start_sequence+1;s!=sequence+1;s++)expected_hash=expected_hash*1664525u+s;logical_launches+=size;}
   j++;
  }while(phase?j<n:(j<10||ns()-w0<(uint64_t)(warm*1e9)));
  if(!phase){warm_ops=j;CK(p_cudaDeviceSynchronize());printf("{\"event\":\"WARMUP_DONE\",\"operations\":%zu,\"elapsed_ns\":%"PRIu64"}\n",j,ns()-w0);}
  else{total_end=ns();if(cache_stats)cache_stats(after);if(api_cnt)f_after=*api_cnt;}
 }
 printf("{\"event\":\"MEASURE_END\"}\n");
 if(B){uint32_t actual[2];CK(p_cudaMemcpy(actual,dev,8,cudaMemcpyDeviceToHost));CK(p_cudaDeviceSynchronize());printf("{\"event\":\"MEASURED_GPU_STATE\",\"hash\":%u,\"sequence\":%u}\n",actual[0],actual[1]);if(actual[0]!=expected_hash||actual[1]!=sequence){fprintf(stderr,"INCORRECT kernel %u %u expected %u %u\n",actual[0],actual[1],expected_hash,sequence);return 11;}}
 else if(!A){if(H){CK(p_cudaMemcpy(output,dev,bytes,cudaMemcpyDeviceToHost));CK(p_cudaDeviceSynchronize());}if(memcmp(input,output,bytes)){fprintf(stderr,"INCORRECT buffer %zu\n",bytes);return 11;}}
 FILE *maps=fopen("/proc/self/maps","r");char line[2048];int memfd_mappings=0;if(maps){while(fgets(line,sizeof(line),maps)){if(strstr(line,"memfd:vmweave")){memfd_mappings++;fprintf(stderr,"BULK_MAP %s",line);}}fclose(maps);}
 printf("{\"event\":\"PATH_STATE\",\"memfd_mappings\":%d,\"P_bulk_env\":\"%s\",\"P_batch_env\":\"%s\"}\n",memfd_mappings,getenv("VMWEAVE_BULK_COPY")?getenv("VMWEAVE_BULK_COPY"):"unset",getenv("VMWEAVE_KERNEL_BATCH")?getenv("VMWEAVE_KERNEL_BATCH"):"unset");
 write_samples(out,"complete",ticks,n);write_samples(out,"submitted",submit,n);
 uint64_t sum=0;for(size_t i=0;i<n;i++)sum+=ticks[i];
 printf("{\"event\":\"RESULT\",\"group\":\"%s\",\"kind\":\"%s\",\"K\":%zu,\"bytes\":%zu,\"operations\":%zu,\"warmup_operations\":%"PRIu64",\"sum_complete_ns\":%"PRIu64",\"loop_elapsed_ns\":%"PRIu64",\"logical_launches\":%"PRIu64",\"measured_launches\":%zu,\"expected_hash\":%u,\"final_sequence\":%u,\"P_wire_calls_before\":%"PRIu64",\"P_wire_calls_after\":%"PRIu64",\"P_health_checks_before\":%"PRIu64",\"P_health_checks_after\":%"PRIu64",\"F_API_calls_delta\":%d,\"correct\":true,\"seed_label\":%u}\n",group,kind,B?size:0,A||B?0:bytes,n,warm_ops,sum,total_end-total_start,logical_launches,B?n*size:0,expected_hash,sequence,before[3],after[3],before[4],after[4],f_after-f_before,seed);
 if(B)CK(p_cuModuleUnload(mod));CK(p_cudaFree(dev));free(input);free(output);free(ticks);free(submit);return 0;
}
