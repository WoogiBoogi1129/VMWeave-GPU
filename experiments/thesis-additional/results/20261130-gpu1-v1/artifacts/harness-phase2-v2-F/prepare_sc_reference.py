from pathlib import Path
import shutil
R=Path('/home/ubuntu/taeuk/.worktrees/thesis-20261130/experiments/ai-passthrough/results/20261026-rodinia-steady/src');D=Path(__file__).resolve().parents[1]/'build/sc-cpu-src';D.mkdir(exist_ok=True)
for f in (R/'streamcluster').iterdir():
 if f.is_file():shutil.copy2(f,D/f.name)
header=(D/'streamcluster_header.cu').read_text().replace('#include <cuda.h>','');(D/'streamcluster_header.cu').write_text(header)
main=(D/'streamcluster_cuda_cpu.cpp').read_text();main=main[:main.index('int main(int argc,char**argv)')]+'''int main(int argc,char**argv){return experiment_main(argc,argv);}\n''';(D/'streamcluster_cuda_cpu.cpp').write_text(main)
(D/'experiment.h').write_text('#pragma once\n#include <time.h>\n#include <unistd.h>\nstatic double exp_elapsed;\nstatic void exp_begin(){}\nstatic void exp_end(){}\n')
s=(R/'streamcluster/streamcluster_cuda.cu').read_text();sig=s[s.index('float pgain('):s.index('\n{\t',s.index('float pgain('))]
serial=s[s.index('\tint number_of_centers_to_close'):s.index('\n\t//=======================================\n\t// DEALLOCATE HOST MEMORY')]
pre='''#include "streamcluster_header.cu"
#include <cmath>
void freeDevMem(){}
void freeHostMem(){}
'''
body='''{
 int num=points->num,dim=points->dim,K=*numcenters,stride=K+1,nThread=num;
 float *work_mem_h=(float*)calloc((num+1)*stride,sizeof(float));
 int count=0; for(int i=0;i<num;i++) if(is_center[i]) center_table[i]=count++;
 memset(switch_membership,0,num*sizeof(bool));
 for(int i=0;i<num;i++){
  float distance=0;for(int j=0;j<dim;j++){float tmp=points->p[i].coord[j]-points->p[x].coord[j]; distance=std::fma(tmp,tmp,distance);}
  float xc=distance*points->p[i].weight;
  if(xc<points->p[i].cost){switch_membership[i]=1;work_mem_h[i*stride+K]+=xc-points->p[i].cost;}
  else work_mem_h[i*stride+center_table[points->p[i].assign]]+=points->p[i].cost-xc;
 }
'''
(D/'pgain_cpu.cpp').write_text(pre+sig+body+serial+'\nfree(work_mem_h);return -gl_cost_of_opening_x;\n}\n')
