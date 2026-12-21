/* Research only. Observer lanes remain independent through the source sum.
   Reject mixed intervals *before* touching a destination or advancing the hint. */
#if defined(GHOST_AVX_STRIP) && !defined(_WIN32) && !defined(GHOST_SKIP_WIDE)
#define WIDE_AVAILABLE() __builtin_cpu_supports("avx512f")
#define WIDE_INLINE __attribute__((target("avx512f"),always_inline)) static inline
typedef struct { __m512d x, y; } observation8;
WIDE_INLINE observation8 observers(const double *p,int q) {
    __m512d lo=_mm512_loadu_pd(p);
    __m512d hi=_mm512_maskz_loadu_pd((1u<<(2*q-8))-1,p+8);
    __m512i index=_mm512_maskz_mov_epi64((1u<<q)-1,_mm512_set_epi64(14,12,10,8,6,4,2,0));
    observation8 o;
    o.x=_mm512_permutex2var_pd(lo,index,hi);
    o.y=_mm512_permutex2var_pd(lo,_mm512_add_epi64(index,_mm512_set1_epi64(1)),hi);
    return o;
}
WIDE_INLINE int wide_p1(const table_t *table,int q,const double *obs,const double *src,
    const double *on,const double *sn,int normal,int kt,const double *wp,int *hint,
    int64_t plane,double *s,double *k,double *t) {
    const double *n=normal?on:sn,*m=normal?sn:on;
    const double *bounds=table->bounds;
    int last=table->intervals,lo=*hint;
    observation8 o=observers(obs,q);
    __m512d X[8],Y[8],R[8],A[8][4];
    const __m512d eps=_mm512_set1_pd(GHOST_EPS);
    for(int j=0;j<q;j++){
        X[j]=_mm512_sub_pd(o.x,_mm512_set1_pd(src[2*j]));
        Y[j]=_mm512_sub_pd(o.y,_mm512_set1_pd(src[2*j+1]));
        __m512d v=_mm512_add_pd(_mm512_mul_pd(X[j],X[j]),_mm512_mul_pd(Y[j],Y[j]));
        R[j]=_mm512_max_pd(_mm512_sqrt_pd(v),eps);
    }
    const double r=_mm_cvtsd_f64(_mm512_castpd512_pd128(R[0]));
    if(lo<0 || r<bounds[lo] || (lo+1<last && r>=bounds[lo+1])){
        int hi=last; lo=0;
        while(lo+1<hi){
            int mid=lo+(hi-lo)/2;
            if(r<bounds[mid])hi=mid;else lo=mid;
        }
    }
    __m512d low=_mm512_set1_pd(bounds[lo]),high=_mm512_set1_pd(bounds[lo+1]);
    __m512d mn=R[0],mx=R[0];
    for(int j=1;j<q;j++){mn=_mm512_min_pd(mn,R[j]);mx=_mm512_max_pd(mx,R[j]);}
    if(_mm512_cmp_pd_mask(mn,low,_CMP_LT_OQ) || _mm512_cmp_pd_mask(mx,high,_CMP_GE_OQ))return 0;
    *hint=lo;
    const double *C=table->coeff+52*(int64_t)lo;
    const __m512d scale=_mm512_sub_pd(high,low);
    __m512d proj[8],proj_t[8],u[8];
    for(int j=0;j<q;j++){
        u[j]=_mm512_div_pd(_mm512_sub_pd(R[j],low),scale);
        proj[j]=_mm512_div_pd(_mm512_add_pd(_mm512_mul_pd(X[j],_mm512_set1_pd(n[0])),
                                            _mm512_mul_pd(Y[j],_mm512_set1_pd(n[1]))),R[j]);
        if(kt)proj_t[j]=_mm512_div_pd(_mm512_add_pd(_mm512_mul_pd(X[j],_mm512_set1_pd(m[0])),
                                                    _mm512_mul_pd(Y[j],_mm512_set1_pd(m[1]))),R[j]);
    }
    for(int c=0;c<4;c++){
        __m512d v[8];
        for(int j=0;j<q;j++)v[j]=_mm512_set1_pd(C[48+c]);
        for(int d=11;d>=0;d--){
            __m512d coeff=_mm512_set1_pd(C[4*d+c]);
            for(int j=0;j<q;j++)v[j]=_mm512_add_pd(_mm512_mul_pd(v[j],u[j]),coeff);
        }
        for(int j=0;j<q;j++)A[j][c]=v[j];
    }
    const __m512i sign=_mm512_set1_epi64(INT64_MIN);
    double reduced[6][2][8];
    for(int c=0;c<(kt?6:4);c++){
        __m512d z0=_mm512_setzero_pd(),z1=z0;
        for(int j=0;j<q;j++){
            __m512d v=A[j][c>=4?c-2:c];
            if(c>=2){
                v=_mm512_mul_pd(v,c>=4?proj_t[j]:proj[j]);
                if((c>=4)?!normal:normal)v=_mm512_castsi512_pd(_mm512_xor_si512(_mm512_castpd_si512(v),sign));
            }
            __m512d v0=_mm512_mul_pd(v,_mm512_set1_pd(wp[2*j]));
            __m512d v1=_mm512_mul_pd(v,_mm512_set1_pd(wp[2*j+1]));
            z0=j?_mm512_add_pd(z0,v0):v0;
            z1=j?_mm512_add_pd(z1,v1):v1;
        }
        _mm512_storeu_pd(reduced[c][0],z0);
        _mm512_storeu_pd(reduced[c][1],z1);
    }
    for(int c=0;c<(kt?6:4);c++){
        double *dst=(c<2?s:c<4?k:t)+(c&1);
        double a=dst[0],b=dst[2*plane],d=dst[4*plane],e=dst[6*plane];
        for(int i=0;i<q;i++){
            double z=reduced[c][0][i],v=reduced[c][1][i];
            a+=z*wp[2*i]; e+=v*wp[2*i+1];
            b+=(c>=4?z:v)*wp[2*i+(c>=4)];d+=(c>=4?v:z)*wp[2*i+(c<4)];
        }
        dst[0]=a;dst[2*plane]=b;dst[4*plane]=d;dst[6*plane]=e;
    }
    return 1;
}
__attribute__((target("avx512f")))
static int wide_run(const table_t *tab,int q,const double *o,const double *src,
    const double *on,const double *sn,int normal,int kt,const double *wp,int *hint,
    int64_t plane,double *s,double *k,double *t){
    if(q==5)return wide_p1(tab,5,o,src,on,sn,normal,kt,wp,hint,plane,s,k,t);
    if(q==7)return wide_p1(tab,7,o,src,on,sn,normal,kt,wp,hint,plane,s,k,t);
    return 0;
}
#endif
