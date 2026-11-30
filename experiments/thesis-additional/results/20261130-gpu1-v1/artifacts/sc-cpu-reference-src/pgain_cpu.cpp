#include "streamcluster_header.cu"
#include <cmath>
void freeDevMem(){}
void freeHostMem(){}
float pgain( long x, Points *points, float z, long int *numcenters, int kmax, bool *is_center, int *center_table, bool *switch_membership, bool isCoordChanged,
							double *serial_t, double *cpu_to_gpu_t, double *gpu_to_cpu_t, double *alloc_t, double *kernel_t, double *free_t){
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
	int number_of_centers_to_close = 0;
	float gl_cost_of_opening_x = z;
	float *gl_lower = &work_mem_h[stride * nThread];
	// compute the number of centers to close if we are to open i
	for(int i=0; i < num; i++)
	{
		if( is_center[i] )
		{
			float low = z;
		    for( int j = 0; j < num; j++ )
			{
				low += work_mem_h[ j*stride + center_table[i] ];
			}
			
		    gl_lower[center_table[i]] = low;
				
		    if ( low > 0 )
			{
				++number_of_centers_to_close;
				work_mem_h[i*stride+K] -= low;
		    }
		}
		gl_cost_of_opening_x += work_mem_h[i*stride+K];
	}

	//if opening a center at x saves cost (i.e. cost is negative) do so; otherwise, do nothing
	if ( gl_cost_of_opening_x < 0 )
	{
		for(int i = 0; i < num; i++)
		{
			bool close_center = gl_lower[center_table[points->p[i].assign]] > 0 ;
			if ( switch_membership[i] || close_center )
			{
				points->p[i].cost = dist(points->p[i], points->p[x], dim) * points->p[i].weight;
				points->p[i].assign = x;
			}
		}
		
		for(int i = 0; i < num; i++)
		{
			if( is_center[i] && gl_lower[center_table[i]] > 0 )
			{
				is_center[i] = false;
			}
		}
		
		if( x >= 0 && x < num)
		{
			is_center[x] = true;
		}
		*numcenters = *numcenters + 1 - number_of_centers_to_close;
	}
	else
	{
		gl_cost_of_opening_x = 0;
	}
	
free(work_mem_h);return -gl_cost_of_opening_x;
}
