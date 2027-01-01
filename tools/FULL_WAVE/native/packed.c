/* Local scratch encoding for single-precision off-diagonal matrix pieces.
   Blocks hold one float maximum and 32 signed fixed-point components.
   All arithmetic using the decoded matrix remains single or double. */
#include "vector.h"
#include <immintrin.h>
#include <float.h>
#include <string.h>

#define NCOMP 32
#define TOP 8388607

/* fw_lanes checks OSXSAVE, the register mask, AVX and AVX2. Compile
   dispatch and the partial group for the original x86-64 target. */
API int fw_lanes(void);
#define FAST __attribute__((target("avx2")))

/* The fixed 32-component groups have no alignment requirement. Move
   exactly twelve bytes at each store, including the end of the file.
   Match the scalar quantizer's double reciprocal and half-away rule. */
static FAST int encode(int n,const float *src,unsigned char *dst,double *err,double *energy){
    __m256d ex=_mm256_setzero_pd(),xx=ex;
    const __m128i pack=_mm_setr_epi8(0,1,2,4,5,6,8,9,10,12,13,14,-1,-1,-1,-1);
    const __m256d sign=_mm256_set1_pd(-0.);
    for(int i=0;i<n;i+=NCOMP){
        __m256 top=_mm256_setzero_ps();
        __m256 invalid=_mm256_setzero_ps();
        for(int j=0;j<NCOMP;j+=8){
            __m256 v=_mm256_andnot_ps(_mm256_set1_ps(-0.f),_mm256_loadu_ps(src+i+j));
            invalid=_mm256_or_ps(invalid,_mm256_cmp_ps(v,_mm256_set1_ps(FLT_MAX),_CMP_NLE_UQ));
            top=_mm256_max_ps(top,v);
        }
        if(_mm256_movemask_ps(invalid))return -1;
        __m128 t=_mm_max_ps(_mm256_castps256_ps128(top),_mm256_extractf128_ps(top,1));
        t=_mm_max_ps(t,_mm_movehl_ps(t,t));
        float peak=_mm_cvtss_f32(_mm_max_ss(t,_mm_shuffle_ps(t,t,1)));
        memcpy(dst,&peak,4);
        dst+=4;
        __m256d expand=_mm256_set1_pd((double)peak/TOP);
        __m256d reduce=_mm256_set1_pd(peak>0.f?(double)TOP/peak:0.);
        for(int j=0;j<NCOMP;j+=4){
            __m256d x=_mm256_cvtps_pd(_mm_loadu_ps(src+i+j));
            __m256d half=_mm256_or_pd(_mm256_set1_pd(.5),_mm256_and_pd(x,sign));
            __m128i q=_mm256_cvttpd_epi32(_mm256_add_pd(_mm256_mul_pd(x,reduce),half));
            __m128i bytes=_mm_shuffle_epi8(q,pack);
            memcpy(dst,&bytes,12);
            dst+=12;
            __m128 restored=_mm256_cvtpd_ps(_mm256_mul_pd(_mm256_cvtepi32_pd(q),expand));
            __m256d delta=_mm256_sub_pd(x,_mm256_cvtps_pd(restored));
            ex=_mm256_add_pd(ex,_mm256_mul_pd(delta,delta));
            xx=_mm256_add_pd(xx,_mm256_mul_pd(x,x));
        }
    }
    double e[4],s[4];
    _mm256_storeu_pd(e,ex);
    _mm256_storeu_pd(s,xx);
    for(int i=0;i<4;i++){*err+=e[i];*energy+=s[i];}
    return 0;
}

static FAST int decode(int n,const unsigned char *src,float *dst){
    const __m128i unpack=_mm_setr_epi8(-1,0,1,2,-1,3,4,5,-1,6,7,8,-1,9,10,11);
    const __m128i bad=_mm_set1_epi32(-TOP-1);
    for(int i=0;i<n;i+=NCOMP){
        float peak;
        memcpy(&peak,src,4);
        if(!isfinite(peak) || peak<0.f)return -1;
        src+=4;
        __m256d expand=_mm256_set1_pd((double)peak/TOP);
        __m128i invalid=_mm_setzero_si128();
        for(int j=0;j<NCOMP;j+=4){
            __m128i bytes=_mm_setzero_si128();
            memcpy(&bytes,src,12);
            src+=12;
            __m128i q=_mm_srai_epi32(_mm_shuffle_epi8(bytes,unpack),8);
            invalid=_mm_or_si128(invalid,_mm_cmpeq_epi32(q,bad));
            __m256d out=_mm256_mul_pd(_mm256_cvtepi32_pd(q),expand);
            _mm_storeu_ps(dst+i+j,_mm256_cvtpd_ps(out));
        }
        if(_mm_movemask_epi8(invalid))return -1;
    }
    return 0;
}

API double fw_pack24(int n,const float *src,unsigned char *dst){
    double err=0.,energy=0.;
    if(n>=256 && fw_lanes()>=4){
        int bulk=n/NCOMP*NCOMP;
        if(encode(bulk,src,dst,&err,&energy))return -1.;
        n-=bulk;
        src+=bulk;
        dst+=(size_t)(bulk/NCOMP)*100;
    }
    while(n>0){
        int count=n>NCOMP?NCOMP:n;
        float peak=0.;
        for(int j=0;j<count;j++){
            float x=fabsf(src[j]);
            if(!isfinite(x))return -1.;
            if(x>peak)peak=x;
        }
        memcpy(dst,&peak,sizeof(peak));
        dst+=sizeof(peak);
        double expand=(double)peak/TOP;
        double reduce=peak>0.f?(double)TOP/peak:0.;
        for(int j=0;j<count;j++){
            double x=src[j],s=x*reduce;
            int q=(int)(s+(s<0.?-.5:.5));
            uint32_t u=(uint32_t)q;
            dst[0]=(unsigned char)u;
            dst[1]=(unsigned char)(u>>8);
            dst[2]=(unsigned char)(u>>16);
            dst+=3;
            double delta=x-(float)(q*expand);
            err+=delta*delta;
            energy+=x*x;
        }
        if(count<NCOMP)memset(dst,0,3*(NCOMP-count));
        src+=count;
        n-=count;
    }
    return energy>0.?sqrt(err/energy):0.;
}

API int fw_unpack24(int n,const unsigned char *src,float *dst){
    if(n>=256 && fw_lanes()>=4){
        int bulk=n/NCOMP*NCOMP;
        if(decode(bulk,src,dst))return -1;
        n-=bulk;
        dst+=bulk;
        src+=(size_t)(bulk/NCOMP)*100;
    }
    while(n>0){
        int count=n>NCOMP?NCOMP:n;
        float peak;
        memcpy(&peak,src,sizeof(peak));
        if(!isfinite(peak) || peak<0.f)return -1;
        src+=sizeof(peak);
        double expand=(double)peak/TOP;
        for(int j=0;j<count;j++){
            uint32_t v=src[0]|((uint32_t)src[1]<<8)|((uint32_t)src[2]<<16);
            int q=(int)(v^0x800000u)-0x800000;
            if(q< -TOP)return -1;
            dst[j]=(float)(q*expand);
            src+=3;
        }
        dst+=count;
        n-=count;
    }
    return 0;
}
