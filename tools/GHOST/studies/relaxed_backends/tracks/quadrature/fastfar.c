/* Vectorized P1 far blocks without tables or gathers.
   G = (j/4) H0(kr), E = (j/4) k H1(kr) / r (time convention e^{+jwt}, H^(2)).
   r >= r1:  G = exp(-jkr) r^-1/2 A(1/r),  E = exp(-jkr) r^-3/2 B(1/r)
   r <  r1:  G = P(s) + Q(s) ln s,         E = alpha/s + R(s) + T(s) ln s,   s = r*r
   A, B, P, Q, R, T are complex polynomials fitted for one wavenumber (fastfar.py).
   All loops run over structure-of-arrays source points, so the compiler vectorizes them. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#define MAXC 24
typedef struct {
    double kr, ki, r1;
    int na, ns;                       /* coefficients per polynomial */
    double a[2*MAXC], b[2*MAXC];      /* in t = (u - uc)*us, u = 1/r, highest first, re/im */
    double uc, us;
    double p[2*MAXC], q[2*MAXC], r[2*MAXC], t[2*MAXC]; /* in v = s*vs - 1 */
    double vs, alpha;
} model;

static inline double from_bits(int64_t v) { double x; memcpy(&x, &v, 8); return x; }
static inline int64_t to_bits(double v) { int64_t x; memcpy(&x, &v, 8); return x; }

#define CHUNK 256
/* r = sqrt(s), 1/r and r^-1/2. Two Newton steps restore r and 1/r to double
   precision; one step leaves r^-1/2 at 6e-9 (KEEP_AMP=1 adds the second). */
#ifdef __AVX512F__
#include <immintrin.h>
#ifndef KEEP_AMP
#define KEEP_AMP 0
#endif
static inline void roots(int n, const double *restrict s, double *restrict r, double *restrict u, double *restrict a) {
    const __m512d h = _mm512_set1_pd(.5), o = _mm512_set1_pd(1.5);
    for (int j = 0; j < n; j += 8) {
        __m512d x = _mm512_loadu_pd(s+j), hx = _mm512_mul_pd(h, x), y = _mm512_rsqrt14_pd(x);
        for (int k = 0; k < 2; ++k) y = _mm512_mul_pd(y, _mm512_fnmadd_pd(_mm512_mul_pd(hx, y), y, o));
        __m512d q = _mm512_mul_pd(x, y), hq = _mm512_mul_pd(h, q), z = _mm512_rsqrt14_pd(q);
        for (int k = 0; k < 1+KEEP_AMP; ++k) z = _mm512_mul_pd(z, _mm512_fnmadd_pd(_mm512_mul_pd(hq, z), z, o));
        _mm512_storeu_pd(r+j, q); _mm512_storeu_pd(u+j, y); _mm512_storeu_pd(a+j, z);
    }
}
#else
static inline void roots(int n, const double *restrict s, double *restrict r, double *restrict u, double *restrict a) {
    #pragma GCC ivdep
    for (int j = 0; j < n; ++j) { r[j] = sqrt(s[j]); u[j] = 1./r[j]; a[j] = sqrt(u[j]); }
}
#endif
/* Large branch. */
static void large(const model *m, int n, const double *restrict s,
                  double *restrict gr, double *restrict gi, double *restrict er, double *restrict ei) {
    const double kr = m->kr, ki = m->ki, uc = m->uc, us = m->us;
    const double *a = m->a, *b = m->b;
    const int na = m->na;
    const double magic = 6755399441055744.0;
    double t[CHUNK], c[CHUNK], d[CHUNK], iu[CHUNK], ar[CHUNK], ai[CHUNK], br[CHUNK], bi[CHUNK], rr[CHUNK], am[CHUNK];
    for (int o = 0; o < n; o += CHUNK) {
        int len = n-o < CHUNK ? n-o : CHUNK;
        const double *restrict ss = s+o;
        roots(len, ss, rr, iu, am);
        #pragma GCC ivdep
        for (int j = 0; j < len; ++j) {
            double r = rr[j], u = iu[j];
            double x = kr*r;                    /* cos x, sin x */
            double w = x*0.63661977236758134308 + magic;
            int64_t q = to_bits(w);
            double f = w - magic;
            double y = x - f*1.57079632679489655800e+00 - f*6.12323399573676603587e-17;
            double y2 = y*y;
            double sn = y + y*y2*(-1.6666666666666632e-01 + y2*(8.3333333333224895e-03 + y2*(-1.9841269829857949e-04
                        + y2*(2.7557313621385722e-06 + y2*(-2.5051132068021698e-08)))));
            double cs = 1. + y2*(-0.5 + y2*(4.1666666666666602e-02 + y2*(-1.3888888888874109e-03
                        + y2*(2.4801587289476729e-05 + y2*(-2.7557314351390663e-07 + y2*2.0875723212981748e-09)))));
            double ps = (q & 1) ? cs : sn, pc = (q & 1) ? sn : cs;
            ps = (q & 2) ? -ps : ps;
            pc = ((q + 1) & 2) ? -pc : pc;
            c[j] = am[j]*pc; d[j] = -am[j]*ps;   /* exp(-jx) r^-1/2 */
            t[j] = (u-uc)*us;
        }
        if (ki != 0.) {
            #pragma GCC ivdep
            for (int j = 0; j < len; ++j) {
                double x = ki*ss[j]*iu[j];       /* Im(k) r <= 0 */
                x = x < -690. ? -690. : x;
                double w = x*1.4426950408889634 + magic;
                double f = w - magic;
                double y = x - f*6.93147180369123816490e-01 - f*1.90821492927058770002e-10;
                double e = 1. + y*(1. + y*(.5 + y*(1./6 + y*(1./24 + y*(1./120 + y*(1./720 + y*(1./5040
                           + y*(1./40320 + y*(1./362880)))))))));
                double p2 = from_bits((to_bits(w) + 1023) << 52);
                e *= p2;
                c[j] *= e; d[j] *= e;
            }
        }
        for (int j = 0; j < len; ++j) { ar[j] = a[0]; ai[j] = a[1]; br[j] = b[0]; bi[j] = b[1]; }
        for (int l = 1; l < na; ++l) {
            const double a0 = a[2*l], a1 = a[2*l+1], b0 = b[2*l], b1 = b[2*l+1];
            for (int j = 0; j < len; ++j) {
                ar[j] = ar[j]*t[j]+a0; ai[j] = ai[j]*t[j]+a1; br[j] = br[j]*t[j]+b0; bi[j] = bi[j]*t[j]+b1;
            }
        }
        for (int j = 0; j < len; ++j) {
            gr[o+j] = ar[j]*c[j]-ai[j]*d[j]; gi[o+j] = ar[j]*d[j]+ai[j]*c[j];
            er[o+j] = (br[j]*c[j]-bi[j]*d[j])*iu[j]; ei[o+j] = (br[j]*d[j]+bi[j]*c[j])*iu[j];
        }
    }
}

static void small(const model *m, int n, const double *restrict s,
                  double *restrict gr, double *restrict gi, double *restrict er, double *restrict ei) {
    double v[CHUNK], ln[CHUNK], w[8][CHUNK];
    const double *co[4] = {m->p, m->q, m->r, m->t};
    const int ns = m->ns;
    const double vs = m->vs, alpha = m->alpha, top = 2./m->vs;
    for (int o = 0; o < n; o += CHUNK) {
        int len = n-o < CHUNK ? n-o : CHUNK;
        const double *restrict ss = s+o;
        #pragma GCC ivdep
        for (int j = 0; j < len; ++j) {
            double x = ss[j] > top ? top : ss[j];  /* rows with larger points are overwritten by the caller */
            v[j] = x*vs - 1.;
            int64_t b = to_bits(x);
            int64_t e = (b - 0x3fe6a09e667f3bcdLL) >> 52;          /* mantissa in [sqrt(.5), sqrt(2)) */
            double y = from_bits(b - (e << 52)) - 1.;
            double fe = from_bits(e + 0x4338000000000000LL) - 6755399441055744.0;
            double z = y/(2.+y), z2 = z*z;
            ln[j] = fe*6.93147180559945309417e-01 + 2.*z*(1. + z2*(1./3 + z2*(1./5 + z2*(1./7 + z2*(1./9 + z2*(1./11 + z2*(1./13)))))));
        }
        for (int c = 0; c < 4; ++c) {
            double *restrict re = w[2*c], *restrict im = w[2*c+1];
            const double *p = co[c];
            for (int j = 0; j < len; ++j) { re[j] = p[0]; im[j] = p[1]; }
            for (int l = 1; l < ns; ++l) {
                const double p0 = p[2*l], p1 = p[2*l+1];
                for (int j = 0; j < len; ++j) { re[j] = re[j]*v[j]+p0; im[j] = im[j]*v[j]+p1; }
            }
        }
        for (int j = 0; j < len; ++j) {
            gr[o+j] = w[0][j]+w[2][j]*ln[j]; gi[o+j] = w[1][j]+w[3][j]*ln[j];
            er[o+j] = alpha/ss[j]+w[4][j]+w[6][j]*ln[j]; ei[o+j] = w[5][j]+w[7][j]*ln[j];
        }
    }
}

/* Kernels at n squared distances. */
void fast_kernels(const model *m, int n, const double *restrict s, double *restrict gr, double *restrict gi,
                  double *restrict er, double *restrict ei, double *restrict scratch) {
    const double s1 = m->r1*m->r1;
    int64_t below = 0;
    for (int j = 0; j < n; ++j) below += s[j] < s1;
    if (below == n) { small(m, n, s, gr, gi, er, ei); return; }
    large(m, n, s, gr, gi, er, ei);
    if (!below) return;
    double *a = scratch, *b = a+n, *c = b+n, *d = c+n;
    small(m, n, s, a, b, c, d);
    #pragma GCC ivdep
    for (int j = 0; j < n; ++j) {
        int k = s[j] < s1;
        gr[j] = k ? a[j] : gr[j]; gi[j] = k ? b[j] : gi[j];
        er[j] = k ? c[j] : er[j]; ei[j] = k ? d[j] : ei[j];
    }
}

/* Same contract as ghost_far_block for width 2, both S and K wanted. acc: (4, mb, nb) complex. */
int fast_far_p1(const model *m, int64_t mb, int64_t nb, int q, const double *obs, const double *src,
                const double *qw, const double *phi, const double *on, const double *sn, const uint8_t *far,
                int obs_normal_deriv, int mirrored, double *restrict S, double *restrict K, double *restrict KT) {
    int64_t np = nb*q, plane = mb*nb;
    double *mem = aligned_alloc(64, ((size_t)(np*12 + nb*(2*12 + 12 + 1) + 64*64)*8 + 63)/64*64);
    if (!mem) return 1;
    double *sx = mem, *sy = sx+np, *dx = sy+np, *dy = dx+np, *s = dy+np, *gr = s+np, *gi = gr+np;
    /* er, ei share the scratch tail */
    double *er = malloc((size_t)np*8*6 + 64);
    if (!er) { free(mem); return 1; }
    double *ei = er+np, *scratch = ei+np;
    double *part = gi+np+8, *acc = part+12*nb;
    double *mk = acc+24*nb;
    for (int l = 0; l < q; ++l) for (int64_t j = 0; j < nb; ++j) {
        sx[l*nb+j] = src[(j*q+l)*2]; sy[l*nb+j] = src[(j*q+l)*2+1];
    }
    for (int64_t i = 0; i < mb; ++i) {
        int any = 0;
        for (int64_t j = 0; j < nb; ++j) { any |= far[i*nb+j]; mk[j] = far[i*nb+j]; }
        if (!any) continue;
        memset(acc, 0, (size_t)nb*24*8);
        const double nx = on[2*i], ny = on[2*i+1];
        for (int k = 0; k < q; ++k) {
            const double ox = obs[(i*q+k)*2], oy = obs[(i*q+k)*2+1];
            #pragma GCC ivdep
            for (int64_t p = 0; p < np; ++p) {
                double a = ox-sx[p], b = oy-sy[p], v = a*a+b*b;
                dx[p] = a; dy[p] = b; s[p] = v > 1e-24 ? v : 1e-24;
            }
            fast_kernels(m, (int)np, s, gr, gi, er, ei, scratch);
            memset(part, 0, (size_t)nb*12*8);
            for (int l = 0; l < q; ++l) {
                const double w0 = qw[l]*phi[2*l], w1 = qw[l]*phi[2*l+1];
                const double *restrict X = dx+l*nb, *restrict Y = dy+l*nb, *restrict A = gr+l*nb, *restrict B = gi+l*nb,
                             *restrict C = er+l*nb, *restrict D = ei+l*nb;
                double *restrict P = part;
                #pragma GCC ivdep
                for (int64_t j = 0; j < nb; ++j) {
                    double po = X[j]*nx+Y[j]*ny, ps = X[j]*sn[2*j]+Y[j]*sn[2*j+1];
                    double ij = obs_normal_deriv ? -po : ps, ji = obs_normal_deriv ? ps : -po;
                    P[j] += w0*A[j]; P[nb+j] += w0*B[j]; P[2*nb+j] += w1*A[j]; P[3*nb+j] += w1*B[j];
                    P[4*nb+j] += w0*C[j]*ij; P[5*nb+j] += w0*D[j]*ij; P[6*nb+j] += w1*C[j]*ij; P[7*nb+j] += w1*D[j]*ij;
                    P[8*nb+j] += w0*C[j]*ji; P[9*nb+j] += w0*D[j]*ji; P[10*nb+j] += w1*C[j]*ji; P[11*nb+j] += w1*D[j]*ji;
                }
            }
            for (int a = 0; a < 2; ++a) {
                const double wo = qw[k]*phi[2*k+a];
                double *restrict T = acc+12*nb*a;
                #pragma GCC ivdep
                for (int64_t p = 0; p < 12*nb; ++p) T[p] += wo*part[p];
            }
        }
        for (int a = 0; a < 2; ++a) for (int b = 0; b < 2; ++b) {
            const double *restrict T = acc+12*nb*a;
            double *restrict so = S+2*((2*a+b)*plane+i*nb), *restrict ko = K+2*((2*a+b)*plane+i*nb);
            #pragma GCC ivdep
            for (int64_t j = 0; j < nb; ++j) {
                so[2*j] = T[2*b*nb+j]*mk[j]; so[2*j+1] = T[(2*b+1)*nb+j]*mk[j];
                ko[2*j] = T[(4+2*b)*nb+j]*mk[j]; ko[2*j+1] = T[(5+2*b)*nb+j]*mk[j];
            }
            if (mirrored) {
                double *restrict to = KT+2*((2*b+a)*plane+i*nb);
                #pragma GCC ivdep
                for (int64_t j = 0; j < nb; ++j) {
                    to[2*j] = T[(8+2*b)*nb+j]*mk[j]; to[2*j+1] = T[(9+2*b)*nb+j]*mk[j];
                }
            }
        }
    }
    free(er); free(mem);
    return 0;
}
int64_t model_size(void) { return sizeof(model); }
