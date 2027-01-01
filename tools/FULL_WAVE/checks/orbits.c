/* Compress one physical panel into all of its signed symmetry sectors.
   Each worker owns a disjoint subset of physical rows. Destinations are
   injective within each map and disjoint across maps. Keep designated
   check rows in double precision before issuing the single precision store. */
#include "../native/vector.h"
#include <emmintrin.h>
#include <string.h>

typedef struct {
    int columns, stride;
    const int *dest, *start, *packed, *probe;
    const double *gain;
    float *out;
    double *witness;
} Orbit;

static inline __m128d read_term(const double *row,int entry) {
    const double *p=row+2*(size_t)(entry&INT32_MAX);
    int64_t sign=(int64_t)((uint64_t)(entry<0)<<63);
    return _mm_xor_pd(_mm_castsi128_pd(_mm_set1_epi64x(sign)),_mm_loadu_pd(p));
}

static inline __m128d sum_terms(const double *row,const int *index,int a,int b) {
    __m128d v=_mm_setzero_pd();
    if(b-a==8){
        for(int k=0;k<8;k++)v=_mm_add_pd(v,read_term(row,index[a+k]));
    }else if(b-a==4){
        for(int k=0;k<4;k++)v=_mm_add_pd(v,read_term(row,index[a+k]));
    }else{
        for(int k=a;k<b;k++)v=_mm_add_pd(v,read_term(row,index[k]));
    }
    return v;
}

static inline void project_one(const double *row,const Orbit *p,int i,int lo,int hi){
    const int dest=p->dest[i];
    if(dest<0)return;
    float *out=p->out+2*(size_t)p->stride*dest;
    __m128d gain=_mm_set1_pd(p->gain[i]);
    int probe=p->probe ? p->probe[i] : -1;
    double *copy=probe<0 ? NULL : p->witness+2*(size_t)p->columns*probe;
    for(int j=lo;j<hi;j++){
        __m128d v=sum_terms(row,p->packed,p->start[j],p->start[j+1]);
        v=_mm_mul_pd(v,gain);
        if(copy)_mm_storeu_pd(copy+2*(size_t)j,v);
        __m128 value=_mm_cvtpd_ps(v);
        memcpy(out+2*(size_t)j,&value,2*sizeof(float));
    }
}

API int fw_orbits(int first,int end,int row_base,int width,const double *input,
                  int count,const Orbit *maps,int parts,const volatile int *stop) {
    for(int i=first;i<end;i++){
        if(*stop)return 1;
        const double *row=input+2*(size_t)i*width;
        for(int j=0;j<parts;j++){
            if(*stop)return 1;
            for(int t=0;t<count;t++){
                const Orbit *p=maps+t;
                int lo=(int)((int64_t)j*p->columns/parts);
                int hi=(int)((int64_t)(j+1)*p->columns/parts);
                project_one(row,p,i+row_base,lo,hi);
            }
        }
    }
    return 0;
}
