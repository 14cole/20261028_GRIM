/* One executor for the study's multi-angle products.
 *
 * A program is a list of phases; a phase is a list of independent tasks; a task
 * is a list of operations run in order. Every caller thread enters
 * ghost_fmm_run with the same arguments and takes tasks from shared counters,
 * so no threading library is needed. A phase starts once every task of the
 * phase before it is complete. Blocks hold one row per unknown and one column
 * per angle, with the angles of a row contiguous.
 *
 * BLAS comes from the caller (SciPy's own zgemm and ztrsm).
 */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <windows.h>
#define YIELD() SwitchToThread()
#else
#include <sched.h>
#define YIELD() sched_yield()
#endif

typedef struct {double re, im;} Z;
typedef struct {float re, im;} C;
typedef void (*Gemm)(const char*, const char*, const int*, const int*, const int*, const Z*, const Z*,
                     const int*, const Z*, const int*, const Z*, Z*, const int*);
typedef void (*Trsm)(const char*, const char*, const char*, const char*, const int*, const int*,
                     const Z*, const Z*, const int*, Z*, const int*);

enum {DENSE, TOEPLITZ, TOEPLITZ_FFT, SINGLE, SOLVE};

typedef struct {
    int64_t kind, rows, cols, transposed, stride, length, source, source_row, target, target_row;
    const void *a;            /* matrix, Toeplitz generator or LU factor */
    const double *left, *right;
    const int64_t *permutation;
    int64_t sign;             /* target = matrix*source (0), += (1) or -= (-1) */
} Op;

typedef struct {Z *p; size_t n;} Buffer;
typedef struct {Buffer a, b, c, twiddle; int length; int failed;} Work;

static Z *need(Work *w, Buffer *b, size_t n)
{
    if (b->n < n) {
        free(b->p);
        b->p = (Z*)malloc(n*sizeof(Z));
        b->n = b->p ? n : 0;
        if (!b->p) w->failed = 1;
    }
    return b->p;
}

/* target(rows x m) = sign*matrix*source(cols x m) + target, matrix row-major or its transpose. */
static void multiply(Gemm gemm, int m, int rows, int cols, const Z *a, int stride, int transposed,
                     const Z *x, Z *y, int sign)
{
    const Z scale = {sign < 0 ? -1. : 1., 0.}, keep = {sign ? 1. : 0., 0.};
    gemm("N", transposed ? "T" : "N", &m, &rows, &cols, &scale, x, &m, a, &stride, &keep, y, &m);
}

/* m simultaneous transforms of length n = 2^a 3^b 5^c (Stockham), result in x. */
static void transform(int n, int m, Z *x, Z *spare, double sign, const Z *twiddle)
{
    Z *in = x, *out = spare;
    int left = n, done = 1;
    while (left > 1) {
        const int radix = left%4 == 0 ? 4 : left%2 == 0 ? 2 : left%3 == 0 ? 3 : 5, part = left/radix;
        for (int j = 0; j < part; j++) {
            double c[5], s[5];
            for (int u = 0; u < radix; u++) {
                const Z t = twiddle[(int64_t)j*u*done%n];
                c[u] = t.re; s[u] = sign < 0 ? t.im : -t.im;
            }
            for (int k = 0; k < done; k++) {
                const Z *a[5]; Z *b[5];
                for (int u = 0; u < radix; u++) {
                    a[u] = in+(size_t)(k+done*(j+part*u))*m;
                    b[u] = out+(size_t)(k+done*(radix*j+u))*m;
                }
                const Z *restrict a0 = a[0], *restrict a1 = a[1];
                Z *restrict b0 = b[0], *restrict b1 = b[1];
#define PUT(target, u, x_, y_) {const double p_ = (x_), q_ = (y_); \
                target[i].re = p_*c[u]-q_*s[u]; target[i].im = p_*s[u]+q_*c[u];}
                if (radix == 2) {
                    for (int i = 0; i < m; i++) {
                        const Z p = a0[i], q = a1[i];
                        b0[i].re = p.re+q.re; b0[i].im = p.im+q.im;
                        PUT(b1, 1, p.re-q.re, p.im-q.im)
                    }
                    continue;
                }
                const Z *restrict a2 = a[2]; Z *restrict b2 = b[2];
                if (radix == 3) {
                    const double g = sign*.86602540378443864676;
                    for (int i = 0; i < m; i++) {
                        const double pr = a1[i].re+a2[i].re, pi = a1[i].im+a2[i].im;
                        const double dr = g*(a1[i].re-a2[i].re), di = g*(a1[i].im-a2[i].im);
                        const double r = a0[i].re-.5*pr, q = a0[i].im-.5*pi;
                        b0[i].re = a0[i].re+pr; b0[i].im = a0[i].im+pi;
                        PUT(b1, 1, r-di, q+dr) PUT(b2, 2, r+di, q-dr)
                    }
                    continue;
                }
                const Z *restrict a3 = a[3]; Z *restrict b3 = b[3];
                if (radix == 4) {
                    for (int i = 0; i < m; i++) {
                        const double pr = a0[i].re+a2[i].re, pi = a0[i].im+a2[i].im;
                        const double qr = a0[i].re-a2[i].re, qi = a0[i].im-a2[i].im;
                        const double er = a1[i].re+a3[i].re, ei = a1[i].im+a3[i].im;
                        const double fr = sign*(a1[i].re-a3[i].re), fi = sign*(a1[i].im-a3[i].im);
                        b0[i].re = pr+er; b0[i].im = pi+ei;
                        PUT(b1, 1, qr-fi, qi+fr) PUT(b2, 2, pr-er, pi-ei) PUT(b3, 3, qr+fi, qi-fr)
                    }
                    continue;
                }
                const Z *restrict a4 = a[4]; Z *restrict b4 = b[4];
                const double c1 = .30901699437494742410, c2 = -.80901699437494742410;
                const double s1 = sign*.95105651629515357212, s2 = sign*.58778525229247312917;
                for (int i = 0; i < m; i++) {
                    const double pr = a1[i].re+a4[i].re, pi = a1[i].im+a4[i].im;
                    const double qr = a2[i].re+a3[i].re, qi = a2[i].im+a3[i].im;
                    const double dr = a1[i].re-a4[i].re, di = a1[i].im-a4[i].im;
                    const double er = a2[i].re-a3[i].re, ei = a2[i].im-a3[i].im;
                    const double ur = a0[i].re+c1*pr+c2*qr, ui = a0[i].im+c1*pi+c2*qi;
                    const double vr = a0[i].re+c2*pr+c1*qr, vi = a0[i].im+c2*pi+c1*qi;
                    const double hr = s1*dr+s2*er, hi = s1*di+s2*ei, kr = s2*dr-s1*er, ki = s2*di-s1*ei;
                    b0[i].re = a0[i].re+pr+qr; b0[i].im = a0[i].im+pi+qi;
                    PUT(b1, 1, ur-hi, ui+hr) PUT(b2, 2, vr-ki, vi+kr)
                    PUT(b3, 3, vr+ki, vi-kr) PUT(b4, 4, ur+hi, ui-hr)
                }
            }
        }
        Z *t = in; in = out; out = t;
        done *= radix; left = part;
    }
    if (in != x) memcpy(x, in, sizeof(Z)*(size_t)n*m);
}

/* T[j,i] = left[j]*g[i-j+rows-1]*right[i], as a circular correlation. */
static void correlate(const Op *o, Work *w, int m, const Z *x, Z *y)
{
    const int rows = (int)o->rows, cols = (int)o->cols, n = (int)o->length;
    const Z *g = (const Z*)o->a;
    Z *t = need(w, &w->a, (size_t)n*m), *spare = need(w, &w->b, (size_t)n*m), *symbol = need(w, &w->c, 2*(size_t)n);
    Z *twiddle = need(w, &w->twiddle, (size_t)n);
    if (w->failed) return;
    if (w->length != n) {
        for (int i = 0; i < n; i++) {
            const double angle = -2*3.14159265358979323846*i/n;
            twiddle[i].re = cos(angle); twiddle[i].im = sin(angle);
        }
        w->length = n;
    }
    memset(symbol, 0, sizeof(Z)*n);
    memcpy(symbol, g+rows-1, sizeof(Z)*cols);
    if (rows > 1) memcpy(symbol+n-rows+1, g, sizeof(Z)*(rows-1));
    transform(n, 1, symbol, symbol+n, 1., twiddle);
    for (int i = 0; i < cols; i++) {
        const double f = o->right[i]; const Z *restrict q = x+(size_t)i*m; Z *restrict d = t+(size_t)i*m;
        for (int k = 0; k < m; k++) {d[k].re = f*q[k].re; d[k].im = f*q[k].im;}
    }
    memset(t+(size_t)cols*m, 0, sizeof(Z)*(size_t)(n-cols)*m);
    transform(n, m, t, spare, -1., twiddle);
    for (int i = 0; i < n; i++) {
        const double c = symbol[i].re/n, s = symbol[i].im/n; Z *restrict d = t+(size_t)i*m;
        for (int k = 0; k < m; k++) {
            const double r = d[k].re, q = d[k].im;
            d[k].re = r*c-q*s; d[k].im = r*s+q*c;
        }
    }
    transform(n, m, t, spare, 1., twiddle);
    for (int j = 0; j < rows; j++) {
        const double f = o->left[j]; const Z *restrict q = t+(size_t)j*m; Z *restrict d = y+(size_t)j*m;
        for (int k = 0; k < m; k++) {d[k].re += f*q[k].re; d[k].im += f*q[k].im;}
    }
}

static void operate(const Op *o, Work *w, Z **buffers, int m, Gemm gemm, Trsm trsm)
{
    const Z *x = buffers[o->source]+(size_t)o->source_row*m;
    Z *y = buffers[o->target]+(size_t)o->target_row*m;
    const int rows = (int)o->rows, cols = (int)o->cols, stride = (int)o->stride;
    if (o->kind == DENSE) {
        multiply(gemm, m, rows, cols, (const Z*)o->a, stride, (int)o->transposed, x, y, (int)o->sign);
    } else if (o->kind == TOEPLITZ_FFT) {
        correlate(o, w, m, x, y);
    } else if (o->kind == TOEPLITZ) {
        Z *t = need(w, &w->a, (size_t)rows*cols);
        if (!t) return;
        for (int j = 0; j < rows; j++) {
            const Z *restrict g = (const Z*)o->a+rows-1-j; Z *restrict d = t+(size_t)j*cols;
            for (int i = 0; i < cols; i++) {
                const double f = o->left[j]*o->right[i];
                d[i].re = f*g[i].re; d[i].im = f*g[i].im;
            }
        }
        multiply(gemm, m, rows, cols, t, cols, 0, x, y, 1);
    } else if (o->kind == SINGLE) {        /* stored in single precision, multiplied in double */
        const int lines = o->transposed ? cols : rows, across = o->transposed ? rows : cols;
        Z *t = need(w, &w->a, (size_t)lines*across);
        if (!t) return;
        for (int j = 0; j < lines; j++) {
            const C *restrict g = (const C*)o->a+(size_t)j*stride; Z *restrict d = t+(size_t)j*across;
            for (int i = 0; i < across; i++) {d[i].re = g[i].re; d[i].im = g[i].im;}
        }
        multiply(gemm, m, rows, cols, t, across, (int)o->transposed, x, y, (int)o->sign);
    } else {                               /* target = (P^T L U)^-1 source, possibly in place */
        const Z one = {1., 0.};
        Z *t = need(w, &w->a, (size_t)rows*m);
        if (!t) return;
        if (o->transposed) {               /* target = (P^T L U)^-T source */
            memcpy(t, x, sizeof(Z)*(size_t)rows*m);
            trsm("R", "U", "N", "N", &m, &rows, &one, (const Z*)o->a, &stride, t, &m);
            trsm("R", "L", "N", "U", &m, &rows, &one, (const Z*)o->a, &stride, t, &m);
            for (int i = 0; i < rows; i++) memcpy(y+(size_t)o->permutation[i]*m, t+(size_t)i*m, sizeof(Z)*m);
            return;
        }
        for (int i = 0; i < rows; i++) memcpy(t+(size_t)i*m, x+(size_t)o->permutation[i]*m, sizeof(Z)*m);
        trsm("R", "L", "T", "U", &m, &rows, &one, (const Z*)o->a, &stride, t, &m);
        trsm("R", "U", "T", "N", &m, &rows, &one, (const Z*)o->a, &stride, t, &m);
        memcpy(y, t, sizeof(Z)*(size_t)rows*m);
    }
}

/* counters holds two zeros per phase: tasks taken and tasks completed. Returns 1 on a failed allocation. */
int ghost_fmm_run(int64_t phases, const int64_t *phase, const int64_t *task, const Op *ops,
                  void **buffers, int64_t angles, int64_t *counters, void *gemm, void *trsm)
{
    Work w;
    memset(&w, 0, sizeof w);
    for (int64_t p = 0; p < phases; p++) {
        const int64_t count = phase[p+1]-phase[p];
        int64_t *taken = counters+2*p, *complete = taken+1, i;
        while ((i = __atomic_fetch_add(taken, 1, __ATOMIC_RELAXED)) < count) {
            const int64_t t = phase[p]+i;
            for (int64_t k = task[t]; k < task[t+1] && !w.failed; k++)
                operate(ops+k, &w, (Z**)buffers, (int)angles, (Gemm)gemm, (Trsm)trsm);
            __atomic_fetch_add(complete, 1, __ATOMIC_RELEASE);
        }
        while (__atomic_load_n(complete, __ATOMIC_ACQUIRE) < count) YIELD();
    }
    free(w.a.p); free(w.b.p); free(w.c.p); free(w.twiddle.p);
    return w.failed;
}
