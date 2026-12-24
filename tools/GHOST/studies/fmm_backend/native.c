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

enum {DENSE, TOEPLITZ, TOEPLITZ_FFT, SINGLE, SOLVE, GATHER, SCATTER, ZERO, FORWARD, ABSORB, BACKWARD};

typedef struct {
    int64_t kind, rows, cols, transposed, stride, length, source, source_row, target, target_row;
    const void *a;            /* matrix, Toeplitz generator, spectrum of one, or LU factor */
    const double *left, *right;
    const int64_t *permutation;
    int64_t sign;             /* target = matrix*source (0), += (1) or -= (-1) */
} Op;

typedef struct {Z *p; size_t n;} Buffer;
enum {LENGTHS = 4, TOGETHER = 16};         /* tables of roots kept per thread; angles per transform, so that it stays in cache */
typedef struct {Buffer a, b, c, twiddle[LENGTHS]; int length[LENGTHS], next, failed;} Work;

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

/* exp(-2 pi i j/n) for j < n */
static const Z *roots(Work *w, int n)
{
    int slot = 0;
    while (slot < LENGTHS && w->length[slot] != n) slot++;
    if (slot == LENGTHS) {
        slot = w->next; w->next = (slot+1)%LENGTHS;
        Z *t = need(w, &w->twiddle[slot], (size_t)n);
        if (!t) return 0;
        for (int i = 0; i < n; i++) {
            const double angle = -2*3.14159265358979323846*i/n;
            t[i].re = cos(angle); t[i].im = sin(angle);
        }
        w->length[slot] = n;
    }
    return w->twiddle[slot].p;
}

/* A Toeplitz matrix T[j,i] = left[j]*g[i-j+rows-1]*right[i] acts as a circular correlation of length n:
 * transform the source, multiply by the matrix's spectrum, transform back. TOGETHER angles at a time. */
static void outward(const Op *o, Work *w, int m, int first, int part, const Z *x, Z *t)
{
    const int cols = (int)o->cols, n = (int)o->length;
    for (int i = 0; i < cols; i++) {
        const double f = o->right[i]; const Z *restrict q = x+(size_t)i*m+first; Z *restrict d = t+(size_t)i*part;
        for (int k = 0; k < part; k++) {d[k].re = f*q[k].re; d[k].im = f*q[k].im;}
    }
    memset(t+(size_t)cols*part, 0, sizeof(Z)*(size_t)(n-cols)*part);
    transform(n, part, t, w->b.p, -1., roots(w, n));
}

static void inward(const Op *o, Work *w, int m, int first, int part, Z *t, Z *y)
{
    const int rows = (int)o->rows, n = (int)o->length;
    transform(n, part, t, w->b.p, 1., roots(w, n));
    for (int j = 0; j < rows; j++) {
        const double f = o->left[j]; const Z *restrict q = t+(size_t)j*part; Z *restrict d = y+(size_t)j*m+first;
        for (int k = 0; k < part; k++) {d[k].re += f*q[k].re; d[k].im += f*q[k].im;}
    }
}

static int prepared(Work *w, int n)
{
    return roots(w, n) && need(w, &w->b, (size_t)n*TOGETHER);
}

#define SLICES(first, part) for (int first = 0, part; first < m && (part = m-first < TOGETHER ? m-first : TOGETHER); first += part)

/* The translations of one tree level share their transforms: each source is transformed once (FORWARD),
 * each pair costs one product with its spectrum (ABSORB), and each target is transformed back once
 * (BACKWARD). A cluster's spectrum has n rows and keeps each slice of angles together. */
static void forward(const Op *o, Work *w, int m, const Z *x, Z *y)
{
    if (prepared(w, (int)o->length)) SLICES(s, part) outward(o, w, m, s, part, x, y+(size_t)o->length*s);
}

static void absorb(const Op *o, int m, const Z *x, Z *y)
{
    const int n = (int)o->length;
    const Z *spectrum = (const Z*)o->a;     /* the transposed matrix has the same one, read backward */
    SLICES(s, part) {
        const Z *from = x+(size_t)n*s; Z *to = y+(size_t)n*s;
        for (int i = 0; i < n; i++) {
            const Z *f = spectrum+(o->transposed && i ? n-i : i);
            const double c = f->re, h = f->im;
            const Z *restrict q = from+(size_t)i*part; Z *restrict d = to+(size_t)i*part;
            for (int k = 0; k < part; k++) {
                const double r = q[k].re, v = q[k].im;
                d[k].re += r*c-v*h; d[k].im += r*h+v*c;
            }
        }
    }
}

static void backward(const Op *o, Work *w, int m, Z *x, Z *y)
{
    if (prepared(w, (int)o->length)) SLICES(s, part) inward(o, w, m, s, part, x+(size_t)o->length*s, y);
}

/* One Toeplitz matrix on its own. */
static void correlate(const Op *o, Work *w, int m, const Z *x, Z *y)
{
    const int rows = (int)o->rows, cols = (int)o->cols, n = (int)o->length;
    const Z *g = (const Z*)o->a;
    Z *t = need(w, &w->a, (size_t)n*TOGETHER), *symbol = need(w, &w->c, 2*(size_t)n);
    if (w->failed || !prepared(w, n)) return;
    memset(symbol, 0, sizeof(Z)*n);
    memcpy(symbol, g+rows-1, sizeof(Z)*cols);
    if (rows > 1) memcpy(symbol+n-rows+1, g, sizeof(Z)*(rows-1));
    transform(n, 1, symbol, symbol+n, 1., roots(w, n));
    SLICES(s, part) {
        outward(o, w, m, s, part, x, t);
        for (int i = 0; i < n; i++) {
            const double c = symbol[i].re/n, h = symbol[i].im/n; Z *restrict d = t+(size_t)i*part;
            for (int k = 0; k < part; k++) {
                const double r = d[k].re, q = d[k].im;
                d[k].re = r*c-q*h; d[k].im = r*h+q*c;
            }
        }
        inward(o, w, m, s, part, t, y);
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
    } else if (o->kind == FORWARD) {
        forward(o, w, m, x, y);
    } else if (o->kind == ABSORB) {
        absorb(o, m, x, y);
    } else if (o->kind == BACKWARD) {
        backward(o, w, m, (Z*)x, y);       /* the spectrum is used up */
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
    } else if (o->kind == GATHER) {        /* listed rows of the source, to consecutive ones */
        for (int i = 0; i < rows; i++) memcpy(y+(size_t)i*m, x+(size_t)o->permutation[i]*m, sizeof(Z)*m);
    } else if (o->kind == ZERO) {
        memset(y, 0, sizeof(Z)*(size_t)rows*m);
    } else if (o->kind == SCATTER) {
        for (int i = 0; i < rows; i++) memcpy(y+(size_t)o->permutation[i]*m, x+(size_t)i*m, sizeof(Z)*m);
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

enum {BUFFERS = 8};

/* counters holds two zeros per phase: tasks taken and tasks completed. The buffer after the
 * last shared one is private to each thread and has ``own`` rows. Returns 1 on a failed allocation. */
int ghost_fmm_run(int64_t phases, const int64_t *phase, const int64_t *task, const Op *ops,
                  void **shared, int64_t count_shared, int64_t own, int64_t angles, int64_t *counters, void *gemm, void *trsm)
{
    Work w;
    void *buffers[BUFFERS] = {0};
    memset(&w, 0, sizeof w);
    for (int64_t i = 0; i < count_shared && i < BUFFERS-1; i++) buffers[i] = shared[i];
    if (own && !(buffers[count_shared] = malloc(sizeof(Z)*(size_t)(own*angles)))) w.failed = 1;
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
    free(own ? buffers[count_shared] : 0);
    free(w.a.p); free(w.b.p); free(w.c.p);
    for (int i = 0; i < LENGTHS; i++) free(w.twiddle[i].p);
    return w.failed;
}

/* Largest squared magnitudes in each angle's column of x and r (n x angles), plain and scaled:
 * out holds |x|, |x| column, |r| and |r| / row, one row each. NaN propagates. */
void ghost_fmm_sizes(const Z *x, const Z *r, const double *row, const double *column, int64_t n, int64_t angles, double *out)
{
    double *restrict xs = out, *restrict xw = out+angles, *restrict rs = out+2*angles, *restrict rw = out+3*angles;
    for (int64_t i = 0; i < n; i++, x += angles, r += angles) {
        const double w = column[i]*column[i], v = 1/(row[i]*row[i]);
        for (int64_t k = 0; k < angles; k++) {
            const double a = x[k].re*x[k].re+x[k].im*x[k].im, b = r[k].re*r[k].re+r[k].im*r[k].im;
            xs[k] = a > xs[k] || a != a ? a : xs[k]; xw[k] = a*w > xw[k] || a*w != a*w ? a*w : xw[k];
            rs[k] = b > rs[k] || b != b ? b : rs[k]; rw[k] = b*v > rw[k] || b*v != b*v ? b*v : rw[k];
        }
    }
}

/* Checksum at the speed of memory. Each step maps the state one-to-one, so a change to any one
 * word always changes the result; several changes cancel with a chance of about 2^-64. */
uint64_t ghost_fmm_digest(const uint8_t *p, int64_t bytes, uint64_t start)
{
    enum {LANES = 32};
    uint64_t h[LANES], w[LANES];
    for (int i = 0; i < LANES; i++) h[i] = start+0x9e3779b97f4a7c15ULL*(uint64_t)(i+1);
    for (; bytes > 0; p += sizeof w, bytes -= (int64_t)sizeof w) {
        if (bytes < (int64_t)sizeof w) {memset(w, 0, sizeof w); memcpy(w, p, (size_t)bytes);}
        else memcpy(w, p, sizeof w);
        for (int i = 0; i < LANES; i++) {h[i] += w[i]; h[i] ^= h[i] << 13; h[i] ^= h[i] >> 7; h[i] ^= h[i] << 17;}
    }
    uint64_t all = start;
    for (int i = 0; i < LANES; i++) {all = (all^h[i])*0xbf58476d1ce4e5b9ULL; all ^= all >> 29;}
    return all;
}
