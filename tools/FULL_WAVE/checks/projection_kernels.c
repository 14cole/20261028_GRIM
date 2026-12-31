/* Signed projection experiment. Build only through checks.projection_trial.
   Each selected term is a pair of doubles. Keep the input summation order. */
#include <emmintrin.h>
#include <complex.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#define EXP __declspec(dllexport)
#else
#define EXP
#endif

typedef struct { const int *start, *index; const double *value; } Map;

static inline __m128d flip(int negative) {
    uint64_t sign=(uint64_t)negative << 63;
    return _mm_castsi128_pd(_mm_set1_epi64x((int64_t)sign));
}

static inline __m128d term(const double *row, int packed) {
    return _mm_xor_pd(flip(packed<0),_mm_loadu_pd(row+2*(size_t)(packed&INT32_MAX)));
}

EXP void trial(int mode,int first,int end,int width,const double *src,
               const int *rows,const Map *p,int cols,double *dst,const int *packed) {
    for(int i=first;i<end;i++){
        int d=rows?rows[i]:i+1;
        if(!d)continue;
        const double *row=src+(size_t)i*2*width;
        double *out=dst+(size_t)(abs(d)-1)*2*cols;
        if(mode==0){
            const double _Complex *z=(const double _Complex *)row;
            double _Complex *v=(double _Complex *)out;
            memset(out,0,(size_t)cols*16);
            for(int j=0;j<width;j++){
                int pos=p->start[j];
                if(pos!=p->start[j+1]){
                    if((p->value[pos]>0.)==(d>0))v[p->index[pos]]+=z[j];
                    else v[p->index[pos]]-=z[j];
                }
            }
        }else if(mode==1){
            memset(out,0,(size_t)cols*16);
            for(int j=0;j<width;j++){
                int pos=p->start[j];
                if(pos!=p->start[j+1]){
                    __m128d op=flip((p->value[pos]<0.)!=(d<0));
                    double *target=out+2*(size_t)p->index[pos];
                    __m128d v=_mm_xor_pd(op,_mm_loadu_pd(row+2*(size_t)j));
                    _mm_storeu_pd(target,_mm_add_pd(_mm_loadu_pd(target),v));
                }
            }
        }else if(mode==2){
            memset(out,0,(size_t)cols*16);
            for(int j=0;j<p->start[width];j++){
                double *target=out+2*(size_t)p->index[j];
                __m128d v=_mm_xor_pd(flip(d<0),term(row,packed[j]));
                _mm_storeu_pd(target,_mm_add_pd(_mm_loadu_pd(target),v));
            }
        }else{
            for(int j=0;j<cols;j++){
                int a=p->start[j],b=p->start[j+1];
                __m128d v=_mm_setzero_pd();
                if(mode==4 && b-a==8){
                    for(int k=0;k<8;k++)v=_mm_add_pd(v,term(row,packed[a+k]));
                }else if(mode==4 && b-a==4){
                    for(int k=0;k<4;k++)v=_mm_add_pd(v,term(row,packed[a+k]));
                }else{
                    for(int k=a;k<b;k++)v=_mm_add_pd(v,term(row,packed[k]));
                }
                _mm_storeu_pd(out+2*(size_t)j,_mm_xor_pd(flip(d<0),v));
            }
        }
    }
}
