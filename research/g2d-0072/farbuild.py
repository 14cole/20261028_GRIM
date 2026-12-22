"""Generate isolated AVX far-kernel experiments against main. Preserve the scalar ABI."""
from pathlib import Path
import subprocess
source=Path('stock/ghost_backend/twod/assembly/native/far.c').read_text()
def once(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b)
def single(s):
    """Specialise S without evaluating dG or its projections in the accumulator."""
    a=s.index('/* P1 S/K hot path')
    b=s.index('/* Accumulate both complex components',a)
    orig=s[a:b]
    # Compile one dedicated single-layer function with no K pointer arithmetic.
    fn='''
__attribute__((target("avx"), always_inline))
static inline int single_p1(const table_t *table, int q, const double *obs,
        const double *src, const double *wp, int *hint, int64_t plane,double *s) {
    __m256d s0=_mm256_loadu2_m128d(s+2*plane,s);
    __m256d s1=_mm256_loadu2_m128d(s+6*plane,s+4*plane);
    for(int i=0;i<q;i++){
        sample_t points[STRIP_LIMIT];
        if(!strip(table,obs[2*i],obs[2*i+1],src,q,hint,points)) return 0;
        __m256d a=_mm256_setzero_pd();
        for(int j=0;j<q;j++){
            __m256d g=_mm256_broadcast_pd((const __m128d *)points[j].value);
            __m256d basis=_mm256_set_pd(wp[2*j+1],wp[2*j+1],wp[2*j],wp[2*j]);
            g=_mm256_mul_pd(g,basis);
            a=j ? _mm256_add_pd(a,g) : g;
        }
        s0=_mm256_add_pd(s0,_mm256_mul_pd(a,_mm256_set1_pd(wp[2*i])));
        s1=_mm256_add_pd(s1,_mm256_mul_pd(a,_mm256_set1_pd(wp[2*i+1])));
    }
    _mm256_storeu2_m128d(s+2*plane,s,s0);
    _mm256_storeu2_m128d(s+6*plane,s+4*plane,s1);
    return 1;
}
__attribute__((target("avx")))
static int only_s(const table_t *table,int q,const double *x,const double *y,
        const double *wp,int *hint,int64_t plane,double *s){
    if(q==5)return single_p1(table,5,x,y,wp,hint,plane,s);
    if(q==7)return single_p1(table,7,x,y,wp,hint,plane,s);
    return single_p1(table,q,x,y,wp,hint,plane,s);
}
'''
    s=s[:b]+fn+s[b:]
    s=once(s,'    if (fast) for (int u', '''    int single = !acc_w && vector && width==2 && want_s && !want_k && q<=8;
    if (fast || single) for (int u''')
    return once(s,'            if (fast && linear_pair','''            if (single && only_s(&table,q,obs_pts+2*i*q,src_pts+2*j*q,wp,&hint,
                    plane,acc_s+2*pair)) continue;
            if (fast && linear_pair''')
def spec(s):
    # Constant q on P1 tiles eliminates all other strip widths and the dispatch.
    s=once(s,"if (vector) ready = strip(","if (vector) ready = strip_dispatch(")
    s=once(s,"/* P1 S/K hot path.", '''__attribute__((target("avx")))
static int strip_dispatch(const table_t *t,double x,double y,const double *src,int q,int *hint,sample_t *p){
    return strip(t,x,y,src,q,hint,p);
}
/* P1 S/K hot path.''')
    return once(s,'__attribute__((target("avx")))\nstatic int strip(','''__attribute__((target("avx"),always_inline))
static inline int strip(''')
def compile_as(tag,s):
    p=Path('generated')/(tag+'.c')
    p.parent.mkdir(exist_ok=True)
    p.write_text(s)
    subprocess.run(['gcc','-O3','-std=c99','-ffp-contract=off','-shared','-fPIC',str(p),'-lm','-o',str(p.with_suffix('.so'))],check=True)
if __name__=='__main__':
    for tag,version in [('rebuilt',source),('single',single(source)),('inline',spec(single(source)))]:
        compile_as(tag,version)
