/* GHOST far-field Galerkin block quadrature. No third-party source.
   Mirrors the numpy far pass in twod/operators.py operation for operation:
   same distances, the same Horner table evaluation as table.c, and the same
   accumulation order, so each far pair receives the same partial sums.
   Pairs outside `far` are skipped; the caller scales them by zero anyway.
   Every call owns its outputs; immutable tables can be shared across threads. */
#include <complex.h>
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#if defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

#define GHOST_EPS 1e-12
#define GHOST_PI 3.14159265358979323846
#define MAX_WIDTH 8

typedef struct {
    int intervals, degree;
    const double *bounds, *coeff;
    double k_re, k_im;
} table_t;

/* Large-argument Hankel expansion for distances beyond a partial table:
   (j/4) H0^(2)(kr) and (j/4) k H1^(2)(kr). Tables stop at -Im(k) r = 128, so
   |kr| >= 128 and eight terms are far below double precision. */
static void asymptotic(const table_t *t, double r, double *out) {
    double complex k = t->k_re + I * t->k_im;
    double complex z = k * r;
    double complex root = csqrt(2.0 / (GHOST_PI * z));
    for (int nu = 0; nu < 2; ++nu) {
        double mu = 4.0 * nu * nu;
        double complex term = 1.0, sum = 1.0, factor = -I / z;
        for (int m = 1; m < 8; ++m) {
            double odd = 2.0 * m - 1.0;
            term *= (mu - odd * odd) / (8.0 * m) * factor;
            sum += term;
        }
        double complex phase = cexp(-I * (z - nu * GHOST_PI / 2.0 - GHOST_PI / 4.0));
        double complex value = 0.25 * I * root * phase * sum;
        if (nu == 1) value *= k;
        out[2 * nu] = creal(value);
        out[2 * nu + 1] = cimag(value);
    }
}

/* Returns 0, or 1 below the table (the caller falls back to exact kernels). */
static int kernel(const table_t *t, double r, int *hint, double *out) {
    const double *bounds = t->bounds;
    int intervals = t->intervals, degree = t->degree;
    if (!(r >= bounds[0])) return 1;
    if (r > bounds[intervals]) {
        asymptotic(t, r, out);
        return 0;
    }
    /* The previous interval usually still holds r; otherwise search exactly as
       table.c does. Bounds increase strictly, so both pick the same interval. */
    int lo = *hint;
    if (!(lo >= 0 && lo < intervals && r >= bounds[lo] && (r < bounds[lo + 1] || lo + 1 == intervals))) {
        int hi = intervals;
        lo = 0;
        while (lo + 1 < hi) {
            int mid = lo + (hi - lo) / 2;
            if (r < bounds[mid]) hi = mid; else lo = mid;
        }
        *hint = lo;
    }
    double x = (r - bounds[lo]) / (bounds[lo + 1] - bounds[lo]);
    const double *base = t->coeff + (int64_t)lo * (degree + 1) * 4;
    for (int c = 0; c < 2; ++c) {
        int offset = 2 * c;
        double re = base[4 * degree + offset], im = base[4 * degree + offset + 1];
        for (int j = degree - 1; j >= 0; --j) {
            re = re * x + base[4 * j + offset];
            im = im * x + base[4 * j + offset + 1];
        }
        out[2 * c] = re;
        out[2 * c + 1] = im;
    }
    return 0;
}

/* Interleave the four real channels of G and its radial derivative.
   Each lane follows the scalar Horner order. Independent source points
   overlap the multiply/add chains without reducing across quadrature nodes. */
#define STRIP_LIMIT 16
typedef struct {
    double dx, dy, dist, value[4];
} sample_t;

#if (defined(__GNUC__) || defined(__clang__)) && defined(__x86_64__) && !defined(GHOST_NO_AVX)
#include <immintrin.h>
#define GHOST_AVX_STRIP 1
#ifdef _WIN32
#include <windows.h>
#undef far
#ifndef PF_AVX_INSTRUCTIONS_AVAILABLE
#define PF_AVX_INSTRUCTIONS_AVAILABLE 39
#endif
#define GHOST_HAS_AVX() IsProcessorFeaturePresent(PF_AVX_INSTRUCTIONS_AVAILABLE)
#else
#define GHOST_HAS_AVX() __builtin_cpu_supports("avx")
#endif
__attribute__((target("avx")))
static int strip(const table_t *t, double ox, double oy, const double *src,
                 int q, int *hint, sample_t *points) {
    const double *base[STRIP_LIMIT];
    double x[STRIP_LIMIT];
    const double *bounds = t->bounds;
    int last = t->intervals, lo = *hint;
    for (int j = 0; j < q; ++j) {
        double dx = ox - src[2*j], dy = oy - src[2*j+1];
        double r = sqrt(dx*dx + dy*dy);
        if (!(r >= GHOST_EPS)) r = GHOST_EPS;
        points[j].dx = dx;
        points[j].dy = dy;
        points[j].dist = r;
        if (r < bounds[0] || r > bounds[last]) return 0;
        if (lo < 0 || r < bounds[lo] || (lo+1 < last && r >= bounds[lo+1])) {
            if (lo > 0 && r < bounds[lo] && r >= bounds[lo-1]) {
                --lo;
            } else if (lo >= 0 && lo+1 < last && r >= bounds[lo+1] &&
                       (lo+2 == last || r < bounds[lo+2])) {
                ++lo;
            } else {
                int hi = last;
                lo = 0;
                while (lo+1 < hi) {
                    int mid = (lo+hi)/2;
                    if (r < bounds[mid]) hi = mid; else lo = mid;
                }
            }
        }
        x[j] = (r-bounds[lo]) / (bounds[lo+1]-bounds[lo]);
        base[j] = t->coeff + (int64_t)lo * 13 * 4;
    }
    *hint = lo;
    /* Most strips use five or seven points. Process all their independent
       recurrences together so the compiler can schedule around latency. */
    #define EVAL_AT(N,offset) do { \
        __m256d u[N], v[N]; \
        for (int j=0; j<(N); ++j) { \
            u[j] = _mm256_set1_pd(x[(offset)+j]); \
            v[j] = _mm256_loadu_pd(base[(offset)+j]+48); \
        } \
        for (int d=11; d>=0; --d) \
            for (int j=0; j<(N); ++j) \
                v[j] = _mm256_add_pd(_mm256_mul_pd(v[j], u[j]), _mm256_loadu_pd(base[(offset)+j]+4*d)); \
        for (int j=0; j<(N); ++j) _mm256_storeu_pd(points[(offset)+j].value, v[j]); \
    } while (0)
    switch (q) {
        case 5: EVAL_AT(5,0); break;
        case 6: EVAL_AT(6,0); break;
        case 7: EVAL_AT(7,0); break;
        case 8: EVAL_AT(8,0); break;
        case 9: EVAL_AT(9,0); break;
        case 16: EVAL_AT(8,0); EVAL_AT(8,8); break;
        default: return 0;
    }
    #undef EVAL_AT
    return 1;
}
/* P1 S/K hot path. Each vector holds the two complex shape functions.
   Keep a complete panel pair local through the outer quadrature so a
   failed table lookup can retry in the regular path without partial sums. */
__attribute__((target("avx"), always_inline))
static inline int pair_p1(const table_t *table, int q, const double *obs,
    const double *src, const double *on, const double *sn, int normal, int kt,
    const double *wp, int *hint, int64_t plane, double *s, double *k, double *t) {
    const double *n = normal ? on : sn;
    const double *m = normal ? sn : on;
    #define PAIR_LOAD(a,b,c) _mm256_loadu2_m128d((a)+2*(c)*plane, (a)+2*(b)*plane)
    __m256d s0 = PAIR_LOAD(s,0,1), s1 = PAIR_LOAD(s,2,3);
    __m256d k0 = PAIR_LOAD(k,0,1), k1 = PAIR_LOAD(k,2,3);
    __m256d t0 = _mm256_setzero_pd(), t1 = t0;
    if (kt) { t0 = PAIR_LOAD(t,0,2); t1 = PAIR_LOAD(t,1,3); }
    #undef PAIR_LOAD
    const __m256d sign = _mm256_set1_pd(-0.);
    for (int i = 0; i < q; ++i) {
        sample_t points[STRIP_LIMIT];
        if (!strip(table, obs[2*i], obs[2*i+1], src, q, hint, points)) return 0;
        __m256d a = _mm256_setzero_pd(), b = a, e = a;
        for (int j = 0; j < q; ++j) {
            const sample_t *p = points+j;
            __m256d basis = _mm256_set_pd(wp[2*j+1], wp[2*j+1], wp[2*j], wp[2*j]);
            __m256d g = _mm256_broadcast_pd((const __m128d *)p->value);
            __m256d d = _mm256_broadcast_pd((const __m128d *)(p->value+2));
            double proj = (p->dx*n[0] + p->dy*n[1]) / p->dist;
            __m256d v = _mm256_mul_pd(d,_mm256_set1_pd(proj));
            if (normal) v = _mm256_xor_pd(v,sign);
            g = _mm256_mul_pd(g,basis);
            v = _mm256_mul_pd(v,basis);
            a = j ? _mm256_add_pd(a,g) : g;
            b = j ? _mm256_add_pd(b,v) : v;
            if (kt) {
                double proj_t = (p->dx*m[0] + p->dy*m[1]) / p->dist;
                __m256d u = _mm256_mul_pd(d,_mm256_set1_pd(proj_t));
                if (!normal) u = _mm256_xor_pd(u,sign);
                u = _mm256_mul_pd(u,basis);
                e = j ? _mm256_add_pd(e,u) : u;
            }
        }
        __m256d l = _mm256_set1_pd(wp[2*i]), r = _mm256_set1_pd(wp[2*i+1]);
        s0 = _mm256_add_pd(s0, _mm256_mul_pd(a,l));
        s1 = _mm256_add_pd(s1, _mm256_mul_pd(a,r));
        k0 = _mm256_add_pd(k0, _mm256_mul_pd(b,l));
        k1 = _mm256_add_pd(k1, _mm256_mul_pd(b,r));
        if (kt) {
            t0 = _mm256_add_pd(t0, _mm256_mul_pd(e,l));
            t1 = _mm256_add_pd(t1, _mm256_mul_pd(e,r));
        }
    }
    /* Preserve the ABI's accumulation into existing caller buffers. */
    #define PUT2(ptr, pos, v) do { \
        double *dst = (ptr)+2*(pos)*plane; \
        _mm_storeu_pd(dst, (v)); \
    } while (0)
    PUT2(s,0,_mm256_castpd256_pd128(s0)); PUT2(s,1,_mm256_extractf128_pd(s0,1));
    PUT2(s,2,_mm256_castpd256_pd128(s1)); PUT2(s,3,_mm256_extractf128_pd(s1,1));
    PUT2(k,0,_mm256_castpd256_pd128(k0)); PUT2(k,1,_mm256_extractf128_pd(k0,1));
    PUT2(k,2,_mm256_castpd256_pd128(k1)); PUT2(k,3,_mm256_extractf128_pd(k1,1));
    if (kt) {
        PUT2(t,0,_mm256_castpd256_pd128(t0)); PUT2(t,2,_mm256_extractf128_pd(t0,1));
        PUT2(t,1,_mm256_castpd256_pd128(t1)); PUT2(t,3,_mm256_extractf128_pd(t1,1));
    }
    #undef PUT2
    return 1;
}

/* Each AVX-512 lane follows one observation node through the original
   Horner and Gauss addition order. This common-interval path commits
   only complete panel pairs. An interval crossing retries the AVX path. */
#if defined(_WIN32)
#ifndef PF_AVX512F_INSTRUCTIONS_AVAILABLE
#define PF_AVX512F_INSTRUCTIONS_AVAILABLE 41
#endif
#define WIDE_AVAILABLE() IsProcessorFeaturePresent(PF_AVX512F_INSTRUCTIONS_AVAILABLE)
#else
#define WIDE_AVAILABLE() __builtin_cpu_supports("avx512f")
#endif

#if defined(__clang__) && __clang_major__ >= 18
__attribute__((target("avx512f,evex512")))
#else
__attribute__((target("avx512f")))
#endif
static int p1_wide(const table_t *table, const double *obs, const double *src,
        const double *on, const double *sn, int normal, int kt,
        const double *wp, int *hint, int64_t plane, double *s, double *k, double *t) {
    enum { q=7 };
    /* Load exactly seven xy pairs. Inactive lane seven duplicates a
       valid point and is ignored by the final ordered accumulation. */
    const double *n=normal?on:sn, *m=normal?sn:on;
    const __m512d p=_mm512_loadu_pd(obs);
    const __m512d tail=_mm512_mask_loadu_pd(p,(__mmask8)((1<<(2*q-8))-1),obs+8);
    const __m512d ox=_mm512_permutex2var_pd(p,_mm512_setr_epi64(0,2,4,6,8,10,12,14),tail);
    const __m512d oy=_mm512_permutex2var_pd(p,_mm512_setr_epi64(1,3,5,7,9,11,13,15),tail);
    __m512d x[8],proj[8],rev[8];
    const double *bounds=table->bounds;
    int lo=*hint,last=table->intervals;
    for(int j=0;j<q;j++){
        __m512d dx=ox-_mm512_set1_pd(src[2*j]),dy=oy-_mm512_set1_pd(src[2*j+1]);
        __m512d r=_mm512_sqrt_pd(dx*dx+dy*dy);
        if (_mm512_cmp_pd_mask(r,_mm512_set1_pd(GHOST_EPS),_CMP_GE_OQ)!=255) return 0;
        if (!j) {
            double r0=_mm_cvtsd_f64(_mm512_castpd512_pd128(r));
            if (lo<0 || r0<bounds[lo] || r0>=bounds[lo+1]) {
                int hi=last;
                lo=0;
                while(lo+1<hi){
                    int mid=(lo+hi)/2;
                    if(r0<bounds[mid]) hi=mid; else lo=mid;
                }
            }
        }
        __m512d left=_mm512_set1_pd(bounds[lo]),right=_mm512_set1_pd(bounds[lo+1]);
        if (_mm512_cmp_pd_mask(r,left,_CMP_GE_OQ)!=255 ||
            _mm512_cmp_pd_mask(r,right,_CMP_LT_OQ)!=255) return 0;
        x[j]=(r-left)/(right-left);
        proj[j]=(dx*_mm512_set1_pd(n[0])+dy*_mm512_set1_pd(n[1]))/r;
        if(kt)rev[j]=(dx*_mm512_set1_pd(m[0])+dy*_mm512_set1_pd(m[1]))/r;
    }
    *hint=lo;
    const double *coef=table->coeff+(int64_t)lo*13*4;
    for(int ch=0;ch<4;ch++){
        __m512d v[8];
        for (int j=0;j<q;j++) v[j]=_mm512_set1_pd(coef[48+ch]);
        for(int d=11;d>=0;--d){
            __m512d c=_mm512_set1_pd(coef[4*d+ch]);
            for(int j=0;j<q;j++) v[j]=v[j]*x[j]+c;
        }
        __m512d a=_mm512_setzero_pd(),b=a,c=a,d=a;
        for(int j=0;j<q;j++){
            __m512d u=v[j],l=_mm512_set1_pd(wp[2*j]),h=_mm512_set1_pd(wp[2*j+1]);
            if(ch>=2) {
                u=u*proj[j];
                if(normal)u=-u;
                if(kt){
                    __m512d w=v[j]*rev[j];
                    if(!normal)w=-w;
                    c=j?c+w*l:w*l; d=j?d+w*h:w*h;
                }
            }
            a=j?a+u*l:u*l; b=j?b+u*h:u*h;
        }
        double *out=(ch<2?s:k)+(ch&1);
        double *tr=t?t+(ch&1):NULL;
        double A[8],B[8],C[8],D[8];
        _mm512_storeu_pd(A,a); _mm512_storeu_pd(B,b);
        _mm512_storeu_pd(C,c); _mm512_storeu_pd(D,d);
        for(int i=0;i<q;i++){
            const double l=wp[2*i],h=wp[2*i+1];
            out[0]+=A[i]*l;out[2*plane]+=B[i]*l;
            out[4*plane]+=A[i]*h;out[6*plane]+=B[i]*h;
            if(ch>=2 && kt){
                tr[0]+=C[i]*l;tr[4*plane]+=D[i]*l;
                tr[2*plane]+=C[i]*h;tr[6*plane]+=D[i]*h;
            }
        }
    }
    return 1;
}

__attribute__((target("avx")))
static int linear_pair(const table_t *table, int q, const double *obs, const double *src,
    const double *on, const double *sn, int normal, int kt, const double *wp, int *hint,
    int64_t plane, double *s, double *k, double *t) {
    if (q==5) return pair_p1(table, 5, obs, src, on, sn, normal, kt, wp, hint, plane, s, k, t);
    if (q==6) return pair_p1(table, 6, obs, src, on, sn, normal, kt, wp, hint, plane, s, k, t);
    if (q==8) return pair_p1(table, 8, obs, src, on, sn, normal, kt, wp, hint, plane, s, k, t);
    return pair_p1(table, 7, obs, src, on, sn, normal, kt, wp, hint, plane, s, k, t);
}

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
/* Accumulate both complex components of two basis functions per vector.
   For width 3 the fourth basis weight is padding. Keep the summation
   order of the scalar path and store only the active coefficients. */
__attribute__((target("avx"), always_inline))
static inline int tensor_pair(const table_t *table, int q, int width,
    const double *obs, const double *src, const double *on, const double *sn,
    int normal, int mirrored, const double *basis, int *hint, int64_t plane,
    double *s, double *k, double *t) {
    const double *n = normal ? on : sn;
    const double *m = normal ? sn : on;
    const __m256d sign = _mm256_set1_pd(-0.);
    /* Keep the weighted sums local until every lookup has succeeded. */
    __m256d S[4][2], K[4][2], T[4][2];
    for (int col = 0; col < width; ++col) {
        for (int r = 0; r < 2; ++r) {
            int64_t p = 2*(width*col+2*r)*plane, j = 2*(2*width*r+col)*plane;
            int two = 2*r+1 < width;
            #define READ2(x,d) _mm256_set_m128d(two ? _mm_loadu_pd((x)+(d)) : _mm_setzero_pd(), _mm_loadu_pd(x))
            S[col][r] = READ2(s+p, 2*plane);
            K[col][r] = READ2(k+p, 2*plane);
            T[col][r] = mirrored ? READ2(t+j, 2*width*plane) : _mm256_setzero_pd();
            #undef READ2
        }
    }
    for (int i = 0; i < q; ++i) {
        sample_t points[STRIP_LIMIT];
        if (!strip(table, obs[2*i], obs[2*i+1], src, q, hint, points)) return 0;
        __m256d a[2], b[2], e[2];
        for (int r = 0; r < 2; ++r)
            a[r] = b[r] = e[r] = _mm256_setzero_pd();
        for (int j = 0; j < q; ++j) {
            const sample_t *p = points+j;
            __m128d low = _mm_loadu_pd(p->value);
            __m128d high = _mm_loadu_pd(p->value+2);
            __m256d g = _mm256_set_m128d(low, low);
            __m256d d = _mm256_set_m128d(high, high);
            double proj = (p->dx*n[0] + p->dy*n[1]) / p->dist;
            __m256d v = _mm256_mul_pd(d, _mm256_set1_pd(proj));
            if (normal) v = _mm256_xor_pd(v, sign);
            __m256d u = _mm256_setzero_pd();
            if (mirrored) {
                double other = (p->dx*m[0] + p->dy*m[1]) / p->dist;
                u = _mm256_mul_pd(d, _mm256_set1_pd(other));
                if (!normal) u = _mm256_xor_pd(u, sign);
            }
            for (int r = 0; r < 2; ++r) {
                __m256d w = _mm256_loadu_pd(basis+8*j+4*r);
                __m256d gs = _mm256_mul_pd(g, w);
                __m256d vs = _mm256_mul_pd(v, w);
                a[r] = j ? _mm256_add_pd(a[r], gs) : gs;
                b[r] = j ? _mm256_add_pd(b[r], vs) : vs;
                if (mirrored) {
                    __m256d us = _mm256_mul_pd(u, w);
                    e[r] = j ? _mm256_add_pd(e[r], us) : us;
                }
            }
        }
        for (int col = 0; col < width; ++col) {
            __m256d w = _mm256_set1_pd(basis[8*i+2*col]);
            for (int r = 0; r < 2; ++r) {
                S[col][r] = _mm256_add_pd(S[col][r], _mm256_mul_pd(a[r], w));
                K[col][r] = _mm256_add_pd(K[col][r], _mm256_mul_pd(b[r], w));
                if (mirrored) T[col][r] = _mm256_add_pd(T[col][r], _mm256_mul_pd(e[r], w));
            }
        }
    }
    for (int col = 0; col < width; ++col) {
        for (int row = 0; row < width; ++row) {
            int64_t pos = 2*(width*col+row)*plane;
            int64_t rev = 2*(width*row+col)*plane;
            #define HALF(X) ((row & 1) ? _mm256_extractf128_pd(X[col][row/2],1) : _mm256_castpd256_pd128(X[col][row/2]))
            _mm_storeu_pd(s+pos, HALF(S));
            _mm_storeu_pd(k+pos, HALF(K));
            if (mirrored) _mm_storeu_pd(t+rev, HALF(T));
            #undef HALF
        }
    }
    return 1;
}

__attribute__((target("avx")))
static int higher_pair(const table_t *table, int q, int width,
    const double *obs, const double *src, const double *on, const double *sn,
    int normal, int mirrored, const double *basis, int *hint, int64_t plane,
    double *s, double *k, double *t) {
    if (width == 3)
        return tensor_pair(table,q,3,obs,src,on,sn,normal,mirrored,basis,hint,plane,s,k,t);
    return tensor_pair(table,q,4,obs,src,on,sn,normal,mirrored,basis,hint,plane,s,k,t);
}
#endif

/* acc[ab] (+)= c * value, matching numpy's complex-by-real products. */
static inline void first_or_add(double *acc, int first, double re, double im, double c) {
    if (first) {
        acc[0] = re * c;
        acc[1] = im * c;
    } else {
        acc[0] = acc[0] + re * c;
        acc[1] = acc[1] + im * c;
    }
}

/* The public wrapper supplies constant widths for the linear, quadratic and
   cubic bases. Inlining lets the compiler unroll those short contractions;
   distances, interpolation and the order of every sum remain unchanged. */
static inline __attribute__((always_inline)) int ghost_far_block_impl(
    int64_t mb, int64_t nb, int q, int width,
    const double *obs_pts, const double *src_pts,
    const double *qw, const double *phi,
    const double *obs_norm, const double *src_norm,
    const uint8_t *far,
    int obs_normal_deriv, int want_s, int want_k, int mirrored,
    double k_re, double k_im,
    int intervals, const double *bounds, int degree, const double *coeff,
    double *acc_s, double *acc_k, double *acc_kt, double *acc_w) {
    if (mb < 0 || nb < 0 || q < 1 || width < 1 || width > MAX_WIDTH || intervals < 1 ||
        degree < 0 || degree > 32 || (!want_s && !want_k) ||
        (want_s && !acc_s) || (want_k && !acc_k) || (want_k && mirrored && !acc_kt))
        return 3;
    table_t table = {intervals, degree, bounds, coeff, k_re, k_im};
    int with_kt = want_k && mirrored;
    const double k2_re = k_re*k_re - k_im*k_im, k2_im = 2*k_re*k_im;
#ifdef GHOST_AVX_STRIP
    int vector = degree == 12 && q >= 5 && (q <= 8 || (!acc_w && (q == 9 || q == 16))) && GHOST_HAS_AVX();
    /* Direct flux additionally accumulates W, which requires the general path. */
    int fast = !acc_w && vector && width == 2 && want_s && want_k && q <= 8;
    int wide = fast && q==7 && WIDE_AVAILABLE();
    double wp[2*STRIP_LIMIT];
    int single = !acc_w && vector && width==2 && want_s && !want_k && q<=8;
    if (fast || single) for (int u = 0; u < 2*q; ++u) wp[u] = qw[u/2]*phi[u];
    int higher = !acc_w && vector && (width == 3 || width == 4) && want_s && want_k;
    double weights[8*STRIP_LIMIT];
    if (higher) {
        for (int a = 0; a < q; ++a)
            for (int b = 0; b < 4; ++b)
                weights[8*a+2*b] = weights[8*a+2*b+1] = b < width ? qw[a]*phi[width*a+b] : 0.;
    }
#endif
    int64_t plane = mb * nb;
    for (int64_t i = 0; i < mb; ++i) {
        const double *on = obs_norm + 2 * i;
        int hint = -1;
        for (int64_t j = 0; j < nb; ++j) {
            int64_t pair = i * nb + j;
            if (!far[pair]) continue;
            const double *sn = src_norm + 2 * j;
#ifdef GHOST_AVX_STRIP
            if (single && only_s(&table,q,obs_pts+2*i*q,src_pts+2*j*q,wp,&hint,
                    plane,acc_s+2*pair)) continue;
            if (wide && p1_wide(&table, obs_pts+2*i*q, src_pts+2*j*q, on, sn,
                    obs_normal_deriv, with_kt, wp, &hint, plane, acc_s+2*pair,
                    acc_k+2*pair, with_kt ? acc_kt+2*pair : NULL)) continue;
            if (fast && linear_pair(&table, q, obs_pts+2*i*q, src_pts+2*j*q, on, sn,
                    obs_normal_deriv, with_kt, wp, &hint, plane, acc_s+2*pair,
                    acc_k+2*pair, with_kt ? acc_kt+2*pair : NULL)) continue;
            if (higher) {
                if (higher_pair(&table, q, width, obs_pts+2*i*q, src_pts+2*j*q,
                        on, sn, obs_normal_deriv, with_kt, weights, &hint, plane,
                        acc_s+2*pair, acc_k+2*pair, with_kt ? acc_kt+2*pair : NULL)) continue;
            }
#endif
            const double *n_ij = obs_normal_deriv ? on : sn;
            const double *n_ji = obs_normal_deriv ? sn : on;
            for (int qi = 0; qi < q; ++qi) {
                double part_s[2 * MAX_WIDTH], part_k[2 * MAX_WIDTH], part_kt[2 * MAX_WIDTH];
                double part_w[2 * MAX_WIDTH];
                double ox = obs_pts[(i * q + qi) * 2], oy = obs_pts[(i * q + qi) * 2 + 1];
                sample_t points[STRIP_LIMIT];
                int ready = 0;
#ifdef GHOST_AVX_STRIP
                if (vector) ready = strip(&table, ox, oy, src_pts + 2*j*q, q, &hint, points);
#endif
                for (int qj = 0; qj < q; ++qj) {
                    double dx, dy, dist, scalar[4];
                    const double *value;
                    if (ready) {
                        dx = points[qj].dx;
                        dy = points[qj].dy;
                        dist = points[qj].dist;
                        value = points[qj].value;
                    } else {
                        dx = ox - src_pts[(j * q + qj) * 2];
                        dy = oy - src_pts[(j * q + qj) * 2 + 1];
                        dist = sqrt(dx * dx + dy * dy);
                        if (!(dist >= GHOST_EPS)) dist = GHOST_EPS;
                        if (kernel(&table, dist, &hint, scalar)) return 2;
                        value = scalar;
                    }
                    double w = qw[qj];
                    const double *phi_s = phi + qj * width;
                    int first = qj == 0;
                    /* On disjoint hats W = n_x^T Hess(G) n_y. The table stores
                       G and -G'. Form the smooth contraction before integration. */
                    if (acc_w) {
                        double a = (dx*on[0] + dy*on[1])/dist;
                        double b = (dx*sn[0] + dy*sn[1])/dist;
                        double ab = a*b;
                        double f = (2*ab - (on[0]*sn[0] + on[1]*sn[1]))/dist;
                        double wr = f*value[2] - ab*(k2_re*value[0] - k2_im*value[1]);
                        double wi = f*value[3] - ab*(k2_im*value[0] + k2_re*value[1]);
                        for (int t = 0; t < width; ++t)
                            first_or_add(part_w + 2*t, first, wr, wi, w * phi_s[t]);
                    }
                    double dk_re = 0., dk_im = 0.;
                    if (want_k) {
                        double proj = dx * n_ij[0] + dy * n_ij[1];
                        proj = proj / dist;
                        dk_re = value[2] * proj;
                        dk_im = value[3] * proj;
                        if (obs_normal_deriv) { dk_re = -dk_re; dk_im = -dk_im; }
                    }
                    for (int b = 0; b < width; ++b) {
                        double c = w * phi_s[b];
                        if (want_s) first_or_add(part_s + 2 * b, first, value[0], value[1], c);
                        if (want_k) first_or_add(part_k + 2 * b, first, dk_re, dk_im, c);
                    }
                    if (with_kt) {
                        double proj = dx * n_ji[0] + dy * n_ji[1];
                        proj = proj / dist;
                        double re = value[2] * proj, im = value[3] * proj;
                        if (!obs_normal_deriv) { re = -re; im = -im; }
                        for (int a = 0; a < width; ++a)
                            first_or_add(part_kt + 2 * a, first, re, im, w * phi_s[a]);
                    }
                }
                double wo = qw[qi];
                const double *phi_o = phi + qi * width;
                for (int a = 0; a < width; ++a) {
                    double c = wo * phi_o[a];
                    for (int b = 0; b < width; ++b) {
                        int64_t at = ((int64_t)(width * a + b) * plane + pair) * 2;
                        if (acc_w) {
                            acc_w[at] += part_w[2*b] * c;
                            acc_w[at + 1] += part_w[2*b + 1] * c;
                        }
                        if (want_s) {
                            acc_s[at] = acc_s[at] + part_s[2 * b] * c;
                            acc_s[at + 1] = acc_s[at + 1] + part_s[2 * b + 1] * c;
                        }
                        if (want_k) {
                            acc_k[at] = acc_k[at] + part_k[2 * b] * c;
                            acc_k[at + 1] = acc_k[at + 1] + part_k[2 * b + 1] * c;
                        }
                    }
                }
                if (with_kt) {
                    for (int b = 0; b < width; ++b) {
                        double c = wo * phi_o[b];
                        for (int a = 0; a < width; ++a) {
                            int64_t at = ((int64_t)(width * a + b) * plane + pair) * 2;
                            acc_kt[at] = acc_kt[at] + part_kt[2 * a] * c;
                            acc_kt[at + 1] = acc_kt[at + 1] + part_kt[2 * a + 1] * c;
                        }
                    }
                }
            }
        }
    }
    return 0;
}

EXPORT int ghost_far_block(
    int64_t mb, int64_t nb, int q, int width,
    const double *obs_pts, const double *src_pts,
    const double *qw, const double *phi,
    const double *obs_norm, const double *src_norm,
    const uint8_t *far,
    int obs_normal_deriv, int want_s, int want_k, int mirrored,
    double k_re, double k_im,
    int intervals, const double *bounds, int degree, const double *coeff,
    double *acc_s, double *acc_k, double *acc_kt) {
    if (width == 2) return ghost_far_block_impl(mb, nb, q, 2, obs_pts, src_pts, qw, phi, obs_norm, src_norm, far, obs_normal_deriv, want_s, want_k, mirrored, k_re, k_im, intervals, bounds, degree, coeff, acc_s, acc_k, acc_kt, NULL);
    if (width == 3) return ghost_far_block_impl(mb, nb, q, 3, obs_pts, src_pts, qw, phi, obs_norm, src_norm, far, obs_normal_deriv, want_s, want_k, mirrored, k_re, k_im, intervals, bounds, degree, coeff, acc_s, acc_k, acc_kt, NULL);
    if (width == 4) return ghost_far_block_impl(mb, nb, q, 4, obs_pts, src_pts, qw, phi, obs_norm, src_norm, far, obs_normal_deriv, want_s, want_k, mirrored, k_re, k_im, intervals, bounds, degree, coeff, acc_s, acc_k, acc_kt, NULL);
    return ghost_far_block_impl(mb, nb, q, width, obs_pts, src_pts, qw, phi, obs_norm, src_norm, far, obs_normal_deriv, want_s, want_k, mirrored, k_re, k_im, intervals, bounds, degree, coeff, acc_s, acc_k, acc_kt, NULL);
}

/* Separate entry point keeps ghost_far_block and older libraries compatible. */
EXPORT int ghost_far_flux_p1(
    int64_t mb, int64_t nb, int q, int width,
    const double *obs_pts, const double *src_pts,
    const double *qw, const double *phi,
    const double *obs_norm, const double *src_norm,
    const uint8_t *far,
    int obs_normal_deriv, int want_s, int want_k, int mirrored,
    double k_re, double k_im,
    int intervals, const double *bounds, int degree, const double *coeff,
    double *acc_s, double *acc_k, double *acc_kt, double *acc_w) {
    if (width != 2 || !acc_w) return 3;
    return ghost_far_block_impl(mb, nb, q, 2, obs_pts, src_pts, qw, phi,
        obs_norm, src_norm, far, obs_normal_deriv, want_s, want_k, mirrored,
        k_re, k_im, intervals, bounds, degree, coeff, acc_s, acc_k, acc_kt, acc_w);
}

/* Tile scatter with the weighting fused in: SystemScatter's
   ufunc.at of (values * scale) * weight[row], without forming the weighted tile.
   Each destination entry gets v*s (complex by real, or complex by complex), then
   times the complex route weight, then one add -- exactly the numpy operations.
   NumPy's complex product on FMA hardware rounds as re = fma(ar, br, -(ai*bi)),
   im = fma(ar, bi, ai*br); `fused` selects that form (the caller probes numpy),
   otherwise the plain two-rounding form. -ffp-contract=off keeps both exact. */
#define GHOST_ROW_BLOCK 16

#define CMUL_PLAIN(re, im, br, bi) do {                                                    \
        double r_ = (re) * (br) - (im) * (bi);                                             \
        double i_ = (re) * (bi) + (im) * (br);                                             \
        (re) = r_; (im) = i_; } while (0)
#define CMUL_FUSED(re, im, br, bi) do {                                                    \
        double r_ = __builtin_fma((re), (br), -((im) * (bi)));                             \
        double i_ = __builtin_fma((re), (bi), (im) * (br));                                \
        (re) = r_; (im) = i_; } while (0)

/* One weighted contribution: v * s (kind 1 real, 2 complex), then * w, then add. */
#define SCATTER_ENTRY(CMUL)                                                                \
    do {                                                                                   \
        const double *v = values + 2 * (b * vb + i * vi + j * vj);                         \
        double re = v[0], im = v[1];                                                       \
        if (scale_kind == 1) {                                                             \
            double f = scale[i * si + j * sj];                                             \
            re = re * f; im = im * f;                                                      \
        } else if (scale_kind == 2) {                                                      \
            const double *f = scale + 2 * (i * si + j * sj);                               \
            CMUL(re, im, f[0], f[1]);                                                      \
        }                                                                                  \
        if (weights) {                                                                     \
            const double *w = weights + 2 * rows[i];                                       \
            CMUL(re, im, w[0], w[1]);                                                      \
        }                                                                                  \
        double *t = matrix + 2 * (r * row_stride + c * column_stride);                     \
        t[0] = t[0] + re; t[1] = t[1] + im;                                                \
    } while (0)

#define DEFINE_SCATTER(NAME, ATTRIBUTE, CMUL)                                              \
static ATTRIBUTE void NAME(                                                                \
    int64_t m, int64_t n, int width, const int64_t *rows, const int64_t *columns,          \
    const int64_t *row_map, const int64_t *column_map,                                     \
    const double *values, int64_t vb, int64_t vi, int64_t vj,                              \
    int scale_kind, const double *scale, int64_t si, int64_t sj, const double *weights,    \
    double *matrix, int64_t row_stride, int64_t column_stride, int blocked) {              \
    for (int64_t b = 0; b < width; ++b) {                                                  \
        if (blocked) {                                                                     \
            for (int64_t i0 = 0; i0 < m; i0 += GHOST_ROW_BLOCK) {                          \
                int64_t i1 = i0 + GHOST_ROW_BLOCK < m ? i0 + GHOST_ROW_BLOCK : m;          \
                for (int64_t j = 0; j < n; ++j) {                                          \
                    int64_t c = column_map[columns[j * width + b]];                        \
                    if (c < 0) continue;                                                   \
                    for (int64_t i = i0; i < i1; ++i) {                                    \
                        int64_t r = row_map[rows[i]];                                      \
                        if (r < 0) continue;                                               \
                        SCATTER_ENTRY(CMUL);                                               \
                    }                                                                      \
                }                                                                          \
            }                                                                              \
            continue;                                                                      \
        }                                                                                  \
        for (int64_t i = 0; i < m; ++i) {                                                  \
            int64_t r = row_map[rows[i]];                                                  \
            if (r < 0) continue;                                                           \
            for (int64_t j = 0; j < n; ++j) {                                              \
                int64_t c = column_map[columns[j * width + b]];                            \
                if (c < 0) continue;                                                       \
                SCATTER_ENTRY(CMUL);                                                       \
            }                                                                              \
        }                                                                                  \
    }                                                                                      \
}

DEFINE_SCATTER(scatter_plain, , CMUL_PLAIN)
#if defined(__GNUC__) && (defined(__x86_64__) || defined(__i386__))
DEFINE_SCATTER(scatter_fused, __attribute__((target("fma"))), CMUL_FUSED)
#define GHOST_HAVE_FUSED 1
#else
#define GHOST_HAVE_FUSED 0
#endif

/* 1 when the mapped destination rows of `rows` are distinct, else 0. */
static int rows_distinct(int64_t m, const int64_t *rows, const int64_t *row_map) {
    int64_t lo = INT64_MAX, hi = -1, count = 0, previous = -1;
    int increasing = 1;
    for (int64_t i = 0; i < m; ++i) {
        int64_t r = row_map[rows[i]];
        if (r < 0) continue;
        if (r <= previous) increasing = 0;
        previous = r;
        if (r < lo) lo = r;
        if (r > hi) hi = r;
        ++count;
    }
    if (increasing || count < 2) return 1;
    int64_t span = hi - lo + 1;
    if (span > ((int64_t)1 << 26)) return 0;
    unsigned char *seen = (unsigned char *)calloc((size_t)((span + 7) / 8), 1);
    if (!seen) return 0;
    int distinct = 1;
    for (int64_t i = 0; i < m && distinct; ++i) {
        int64_t r = row_map[rows[i]];
        if (r < 0) continue;
        int64_t k = r - lo;
        if (seen[k >> 3] & (1u << (k & 7))) distinct = 0;
        seen[k >> 3] |= (unsigned char)(1u << (k & 7));
    }
    free(seen);
    return distinct;
}

/* matrix[row_map[rows[i]], column_map[columns[j*width + b]]] += (v(b,i,j) * s(i,j)) * w[rows[i]]
   for b, i, j, skipping unmapped nodes. v(b,i,j) = values[b*vb + i*vi + j*vj] and
   s(i,j) = scale[i*si + j*sj] use element strides (complex values; real or complex
   scale), so a transposed or strided accumulator plane needs no contiguous copy;
   scale_kind 0/1/2 is no, real or complex scale; weights may be NULL (unit weight).

   Entries are added in the order of ufunc.at over (b, i, j). When the destination
   rows run contiguously (row_stride 1) and the rows map to distinct destination
   rows, the loop is blocked over 16 rows with j outside: for fixed b an entry can
   then repeat only across j, whose order is kept, so every sum is bitwise the same
   while writes walk down contiguous columns. Returns 1 on an index outside the
   destination, 3 on invalid arguments, 4 if a fused product was requested without
   compiler support. */
/* Compact the mapped P1 columns once per route. Keep b, i, j order,
   including for repeated row and column indices. Read the source and real scale
   along their contiguous dimension, with a bounded stack index. */
#define ROUTE_LIMIT 512
#define ROUTE_ARGS int64_t m, int64_t n, const int64_t *rows, const int64_t *columns, \
    const int64_t *row_map, const int64_t *column_map, const double *values, \
    int64_t vb, int64_t vi, const double *scale, int64_t si, const double *weights, \
    double *matrix, int64_t row_stride, int64_t column_stride
#define ROUTE_CALL m,n,rows,columns,row_map,column_map,values,vb,vi,scale,si,weights,matrix,row_stride,column_stride
#define ROUTE_IMPL(name, attr, CMUL) \
static attr void name(ROUTE_ARGS) { \
    int64_t at[ROUTE_LIMIT], dst[ROUTE_LIMIT]; \
    for(int64_t b=0;b<2;b++) { \
        int count=0; \
        for(int64_t j=0;j<n;j++){ \
            int64_t c=column_map[columns[2*j+b]]; \
            if(c<0)continue; \
            at[count]=j;dst[count]=2*c*column_stride;++count; \
        } \
        for(int64_t i=0;i<m;i++){ \
            int64_t r=row_map[rows[i]]; \
            if(r<0)continue; \
            const double *src=values+2*(b*vb+i*vi), *s=scale+i*si; \
            double *out=matrix+2*r*row_stride; \
            const double *w=weights+2*rows[i]; \
            for(int z=0;z<count;z++){ \
                int64_t j=at[z]; \
                double re=src[2*j]*s[j], im=src[2*j+1]*s[j]; \
                CMUL(re,im,w[0],w[1]); \
                double *v=out+dst[z]; v[0]+=re; v[1]+=im; \
            } \
        } \
    } \
}
ROUTE_IMPL(route_plain,,CMUL_PLAIN)
#if GHOST_HAVE_FUSED
ROUTE_IMPL(route_fused,__attribute__((target("fma"))),CMUL_FUSED)
#endif

EXPORT int ghost_scatter_tile(
    int64_t m, int64_t n, int width,
    const int64_t *rows, const int64_t *columns,
    const int64_t *row_map, const int64_t *column_map, int64_t node_count,
    const double *values, int64_t vb, int64_t vi, int64_t vj,
    int scale_kind, const double *scale, int64_t si, int64_t sj,
    const double *weights, int fused,
    double *matrix, int64_t nrows, int64_t ncols, int64_t row_stride, int64_t column_stride) {
    if (m < 0 || n < 0 || width < 1 || node_count < 0 || nrows < 0 || ncols < 0 ||
        scale_kind < 0 || scale_kind > 2 || (scale_kind && !scale) || !values || !matrix) return 3;
    if (fused && !GHOST_HAVE_FUSED) return 4;
    for (int64_t i = 0; i < m; ++i) {
        if (rows[i] < 0 || rows[i] >= node_count) return 1;
        if (row_map[rows[i]] >= nrows) return 1;
    }
    for (int64_t j = 0; j < n * width; ++j) {
        if (columns[j] < 0 || columns[j] >= node_count) return 1;
        if (column_map[columns[j]] >= ncols) return 1;
    }
    if(weights && width==2 && vj==1 && sj==1 && scale_kind==1 && n>=16 && n<=ROUTE_LIMIT && m>=8){
#if GHOST_HAVE_FUSED
        if(fused) route_fused(ROUTE_CALL);
        else
#endif
        route_plain(ROUTE_CALL);
        return 0;
    }
    int blocked = row_stride == 1 && rows_distinct(m, rows, row_map);
#if GHOST_HAVE_FUSED
    if (fused) {
        scatter_fused(m, n, width, rows, columns, row_map, column_map, values, vb, vi, vj,
                      scale_kind, scale, si, sj, weights, matrix, row_stride, column_stride, blocked);
        return 0;
    }
#endif
    scatter_plain(m, n, width, rows, columns, row_map, column_map, values, vb, vi, vj,
                  scale_kind, scale, si, sj, weights, matrix, row_stride, column_stride, blocked);
    return 0;
}

/* 1 when this build can form NumPy's fused complex product. */
EXPORT int ghost_scatter_has_fused(void) { return GHOST_HAVE_FUSED; }

/* matrix[row_map[rows[i]], column_map[columns[j, b]]] += values[b, i, j] for b, i, j in
   order, skipping unmapped nodes: SystemScatter.scatter_add_columns for one route. The
   caller forms the weighted values with numpy, so sums match its ufunc.at exactly. */
EXPORT int ghost_scatter_columns(
    int64_t m, int64_t n, int width,
    const int64_t *rows, const int64_t *columns,
    const int64_t *row_map, const int64_t *column_map, int64_t node_count,
    const double *values,
    double *matrix, int64_t nrows, int64_t ncols, int64_t row_stride, int64_t column_stride) {
    if (m < 0 || n < 0 || width < 1 || node_count < 0 || nrows < 0 || ncols < 0) return 3;
    for (int64_t i = 0; i < m; ++i)
        if (rows[i] < 0 || rows[i] >= node_count) return 1;
    for (int64_t j = 0; j < n * width; ++j)
        if (columns[j] < 0 || columns[j] >= node_count) return 1;
    for (int b = 0; b < width; ++b) {
        for (int64_t i = 0; i < m; ++i) {
            int64_t r = row_map[rows[i]];
            if (r < 0) continue;
            if (r >= nrows) return 1;
            const double *v = values + ((int64_t)b * m + i) * n * 2;
            for (int64_t j = 0; j < n; ++j) {
                int64_t c = column_map[columns[j * width + b]];
                if (c < 0) continue;
                if (c >= ncols) return 1;
                double *target = matrix + 2 * (r * row_stride + c * column_stride);
                target[0] = target[0] + v[2 * j];
                target[1] = target[1] + v[2 * j + 1];
            }
        }
    }
    return 0;
}
