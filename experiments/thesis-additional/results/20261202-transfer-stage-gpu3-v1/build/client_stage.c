#define _GNU_SOURCE
#include <dlfcn.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>
#include <sys/socket.h>
#include <unistd.h>
typedef int (*exchange_fn)(uint32_t,const void*,size_t,void*,size_t,size_t*);
struct row {uint64_t start,send,end,bytes;unsigned direction;int rc;};
static struct row rows[32768];
static unsigned used;
static __thread struct row *active;
static uint64_t now(void){struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return (uint64_t)t.tv_sec*1000000000+t.tv_nsec;}
ssize_t send(int fd,const void *buf,size_t n,int flags){
 static ssize_t(*real_send)(int,const void*,size_t,int);if(!real_send)real_send=dlsym(RTLD_NEXT,"send");
 if(active && !active->send && n==24){const uint32_t *p=buf;if(p[0]==0x32574d56 && (p[1]==0x1012 || p[1]==0x7ff3))active->send=now();}
 return real_send(fd,buf,n,flags);
}
int vmweave_broker_exchange(uint32_t api,const void *in,size_t n,void *out,size_t cap,size_t *got){
 static exchange_fn real;if(!real)real=dlsym(RTLD_NEXT,"vmweave_broker_exchange");if(!real)_exit(91);
 if(api!=0x1012 || n<48)return real(api,in,n,out,cap,got);
 if(used==32768)_exit(92);struct row *r=&rows[used++];r->direction=*(const uint32_t*)in;r->bytes=*(const uint64_t*)((const char*)in+40);
 active=r;r->start=now();int rc=real(api,in,n,out,cap,got);r->end=now();r->rc=rc;active=NULL;return rc;
}
__attribute__((destructor)) static void finish(void){
 const char *p=getenv("VMW_STAGE_FILE");if(!p)return;FILE*f=fopen(p,"w");if(!f)return;
 fprintf(f,"index,pid,direction,bytes,start_ns,send_ns,end_ns,rc\n");
 for(unsigned i=0;i<used;i++){struct row*r=&rows[i];fprintf(f,"%u,%d,%u,%lu,%lu,%lu,%lu,%d\n",i,getpid(),r->direction,r->bytes,r->start,r->send,r->end,r->rc);}fclose(f);
}
