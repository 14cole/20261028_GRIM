/* The building steps of the direct inverse (ghost_backend/fmm/inverse.py) for one tree level.
 *
 * Matrices are stored by rows. BLAS and LAPACK read them by columns, so to them each one
 * is its transpose. Threads enter a function together and take tasks from a counter.
 */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#if defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

typedef struct {double re, im;} Z;
typedef void (*Gemm)(const char*, const char*, const int*, const int*, const int*, const Z*, const Z*, const int*,
                     const Z*, const int*, const Z*, Z*, const int*);
typedef void (*Trsm)(const char*, const char*, const char*, const char*, const int*, const int*,
                     const Z*, const Z*, const int*, Z*, const int*);
typedef void (*Getrf)(const int*, const int*, Z*, const int*, int*, int*);
typedef struct {Gemm gemm; Trsm trsm; Getrf getrf;} Blas;

static const Z ONE = {1, 0}, MINUS = {-1, 0};

/* c += sign a b, with c rows x cols and b inner x cols */
static void multiply(const Blas *l, int rows, int cols, int inner, const Z *a, int da, const Z *b, int db, Z *c, int dc, int sign)
{
    if (rows && cols && inner) l->gemm("N", "N", &cols, &rows, &inner, sign < 0 ? &MINUS : &ONE, b, &db, a, &da, &ONE, c, &dc);
}

typedef struct {                  /* rows of coefficients that couple a cluster to the outside */
    const double *weight;
    const Z *a;                   /* entry (i, j) is a[i*down+j*across]; one of the steps is 1 */
    int64_t rows, down, across;
} Part;

typedef struct {
    int64_t equations, sources;                  /* there are as many unknowns as equations */
    const double *row, *source, *unknown;        /* scales */
    const Part *part[2]; int64_t parts[2];       /* equations, sources */
    const Z *a; int64_t stride;                  /* the cluster's own block */
    const Z *v; int64_t v_stride;                /* sources = v unknowns, or 0 where they coincide */
    /* Results. Orders list the kept entries first, except that the solved unknowns come first. */
    int64_t kept, kept_sources;
    int64_t *order[3];                           /* equations, sources, unknowns */
    Z *lasting, *passing;                        /* two allocations; see layout() */
} Cluster;

typedef struct {
    int64_t clusters, oversampling, random_size;
    double share, tolerance;      /* share: expected rank over the cluster's size */
    Cluster *cluster;
    const Z *random;
} Level;

/* order and factors of a (n x h by columns) = P l u */
static int factor(const Blas *l, int n, int h, Z *a, int *pivot, int64_t *order)
{
    int info = 0;
    if (n && h) l->getrf(&n, &h, a, &n, pivot, &info);
    for (int i = 0; i < n; i++) order[i] = i;
    for (int i = 0; i < (n < h ? n : h); i++) {
        const int64_t t = order[i]; order[i] = order[pivot[i]-1]; order[pivot[i]-1] = t;
    }
    return info < 0;
}

/* Kept indices and interpolation of one side: t (others x kept, by rows). Returns the rank or -1. */
static int64_t interpolate(const Level *o, const Blas *l, const Cluster *c, int side, int64_t *order, Z **t)
{
    const int n = (int)(side ? c->sources : c->equations);
    const double *scale = side ? c->source : c->row;
    int64_t most = 0, rank = 0;
    for (int64_t p = 0; p < c->parts[side]; p++) if (c->part[side][p].rows > most) most = c->part[side][p].rows;
    const int64_t expected = (int64_t)(1.1*o->share*n)+o->oversampling;
    int h = expected < n ? (int)expected : n;
    Z *y = 0, *mix = 0;
    int *pivot = (int*)malloc(sizeof(int)*(n+1));
    for (;; h = 2*h < n ? 2*h : n) {
        y = (Z*)calloc((size_t)n*h+1, sizeof(Z)); mix = (Z*)malloc(sizeof(Z)*(size_t)(most*h+1));
        if (!y || !mix || !pivot) {free(y); free(mix); free(pivot); return -1;}
        int64_t at = 0;
        for (int64_t p = 0; p < c->parts[side]; p++) {
            const Part q = c->part[side][p];
            const int m = (int)q.rows, ld = (int)(q.across == 1 ? q.down : q.across);
            for (int64_t k = 0; k < h; k++) for (int64_t i = 0; i < m; i++) {
                const Z g = o->random[at]; const double w = q.weight[i];
                if (++at == o->random_size) at = 0;
                mix[k*m+i].re = w*g.re; mix[k*m+i].im = w*g.im;
            }
            if (m) l->gemm(q.across == 1 ? "N" : "T", "N", &n, &h, &m, &ONE, q.a, &ld, mix, &m, &ONE, y, &n);
        }
        free(mix);
        for (int64_t k = 0; k < h; k++) for (int64_t i = 0; i < n; i++) {y[k*n+i].re /= scale[i]; y[k*n+i].im /= scale[i];}
        if (factor(l, n, h, y, pivot, order)) {free(y); free(pivot); return -1;}
        rank = 0;
        for (int64_t k = 0; k < h; k++) if (hypot(y[k*n+k].re, y[k*n+k].im) > o->tolerance) rank = k+1;
        if (h == n || rank <= h-o->oversampling/2) break;
        free(y);
    }
    free(pivot);
    /* y[others] = l2 l1^-1 y[kept] */
    const int r = (int)rank, rest = n-r;
    if (r && rest) l->trsm("R", "L", "N", "U", &rest, &r, &ONE, y, &n, y+r, &n);
    *t = (Z*)malloc(sizeof(Z)*((size_t)rest*r+1));
    if (*t) for (int64_t i = 0; i < rest; i++) for (int64_t k = 0; k < r; k++) {
        const Z v = y[k*n+r+i]; const double f = scale[order[r+i]]/scale[order[k]];
        (*t)[i*r+k].re = f*v.re; (*t)[i*r+k].im = f*v.im;
    }
    free(y);
    return *t ? rank : -1;
}

static int eliminate(const Level *o, const Blas *l, Cluster *c)
{
    const int n = (int)c->equations, m = (int)c->sources;
    Z *tr = 0, *tc = 0;
    c->lasting = c->passing = 0;
    c->kept = interpolate(o, l, c, 0, c->order[0], &tr);
    c->kept_sources = c->kept < 0 ? -1 : interpolate(o, l, c, 1, c->order[1], &tc);
    if (c->kept_sources < 0) {free(tr); free(tc); return 2;}
    const int k = (int)c->kept, s = n-k, w = (int)c->kept_sources, d = m-w;
    const int64_t *rows = c->order[0], *sources = c->order[1], *unknown = c->order[2];
    /* lasting: tr (s x k), tc (w x d), triangles (s x s by columns), below (k x s), back (s x k), emit (w x s)
     * passing: own block (k x k), radiation (w x k) of the kept unknowns */
    const size_t size = (size_t)s*k+(size_t)w*d+(size_t)s*s+(size_t)k*s+(size_t)s*k+(size_t)w*s;
    Z *at = c->lasting = (Z*)malloc(sizeof(Z)*(size+1)), *own = c->passing = (Z*)malloc(sizeof(Z)*((size_t)(k+w)*k+1));
    Z *space = (Z*)malloc(sizeof(Z)*((size_t)(n+m)*n+1));
    int *pivot = (int*)malloc(sizeof(int)*(s+1));
    if (!at || !own || !space || !pivot) {free(tr); free(tc); free(space); free(pivot); return 2;}
    Z *lu = at+(size_t)s*k+(size_t)w*d, *below = lu+(size_t)s*s, *back = below+(size_t)k*s, *emit = back+(size_t)s*k;
    memcpy(at, tr, sizeof(Z)*(size_t)s*k);
    Z *spread = at+(size_t)s*k;
    for (int64_t i = 0; i < d; i++) for (int64_t j = 0; j < w; j++) spread[j*d+i] = tc[i*w+j];
    free(tr); free(tc);
    tr = at;

    /* The equations that no longer see the outside, equilibrated; pivoting picks the unknowns they determine. */
    Z *kept = space, *b = space+(size_t)k*n;                 /* k x n and s x n */
    for (int64_t i = 0; i < n; i++) memcpy(space+i*n, c->a+rows[i]*c->stride, sizeof(Z)*n);
    multiply(l, s, n, k, tr, k, kept, n, b, n, -1);
    for (int64_t i = 0; i < s; i++) for (int64_t j = 0; j < n; j++) {
        const double f = 1/(c->row[rows[k+i]]*c->unknown[j]);
        b[i*n+j].re *= f; b[i*n+j].im *= f;
    }
    if (factor(l, n, s, b, pivot, c->order[2])) {free(space); free(pivot); return 2;}
    free(pivot);
    if (s && k) l->trsm("R", "L", "N", "U", &k, &s, &ONE, b, &n, b+s, &n);
    for (int64_t i = 0; i < s; i++) {
        const double p = c->unknown[unknown[i]];
        for (int64_t j = 0; j < k; j++) {
            const double f = c->unknown[unknown[s+j]]/p; const Z v = b[i*n+s+j];
            back[i*k+j].re = f*v.re; back[i*k+j].im = f*v.im;
        }
        /* Undo the scaling inside the factors. */
        for (int64_t j = 0; j < s; j++) {
            const double q = c->unknown[unknown[j]], f = j > i ? q/p : q*c->row[rows[k+i]]; const Z v = b[i*n+j];
            lu[i*s+j].re = f*v.re; lu[i*s+j].im = f*v.im;
        }
    }
    for (int64_t i = 0; i < k; i++) {
        for (int64_t j = 0; j < s; j++) below[i*s+j] = kept[i*n+unknown[j]];
        for (int64_t j = 0; j < k; j++) own[i*k+j] = kept[i*n+unknown[s+j]];
    }
    multiply(l, k, k, s, below, s, back, k, own, k, -1);
    /* sources = v z + g, seen on the kept ones */
    Z *v = space;
    if (c->v) {
        for (int64_t i = 0; i < m; i++) memcpy(v+i*n, c->v+sources[i]*c->v_stride, sizeof(Z)*n);
        multiply(l, w, n, d, spread, d, v+(size_t)w*n, n, v, n, 1);
    } else {
        memset(v, 0, sizeof(Z)*(size_t)w*n);
        for (int64_t i = 0; i < w; i++) {
            v[i*n+sources[i]].re = 1;
            for (int64_t j = 0; j < d; j++) v[i*n+sources[w+j]] = spread[i*d+j];
        }
    }
    Z *radiation = own+(size_t)k*k;
    for (int64_t i = 0; i < w; i++) {
        for (int64_t j = 0; j < s; j++) emit[i*s+j] = v[i*n+unknown[j]];
        for (int64_t j = 0; j < k; j++) radiation[i*k+j] = v[i*n+unknown[s+j]];
    }
    multiply(l, w, k, s, emit, s, back, k, radiation, k, -1);
    free(space);
    return 0;
}

/* Returns 0, or 2 without memory. */
EXPORT int ghost_fmm_eliminate(const Level *o, const Blas *l, int64_t *next)
{
    int64_t i;
    int status = 0;
    while (!status && (i = __atomic_fetch_add(next, 1, __ATOMIC_RELAXED)) < o->clusters) status = eliminate(o, l, o->cluster+i);
    return status;
}

EXPORT void ghost_fmm_free(void *p) {free(p);}

typedef struct {                  /* target += sum over factors, or a selection of a stored block */
    Z *target; int64_t stride, rows, cols;
    const Z *near; int64_t near_stride; const int64_t *row, *col;
    int64_t first, last;          /* factors */
} Block;

typedef struct {                  /* left^T T right (left = 0: T right), T[j, i] = l[j] g[i-j+rows-1] r[i] */
    const Z *left; int64_t left_stride;
    const Z *right; int64_t right_stride;
    int64_t rows, cols;
    const Z *g; const double *l, *r;
} Factor;

EXPORT int ghost_fmm_blocks(const Block *block, int64_t count, const Factor *factors, const Blas *l, int64_t *next)
{
    int64_t i, size = 0;
    Z *space = 0;
    while ((i = __atomic_fetch_add(next, 1, __ATOMIC_RELAXED)) < count) {
        const Block b = block[i];
        const int rows = (int)b.rows, cols = (int)b.cols, stride = (int)b.stride;
        if (!rows || !cols) continue;
        if (b.near) for (int64_t j = 0; j < rows; j++) {
            const Z *from = b.near+b.row[j]*b.near_stride; Z *to = b.target+j*b.stride;
            for (int64_t k = 0; k < cols; k++) to[k] = from[b.col[k]];
        }
        for (int64_t t = b.first; t < b.last; t++) {
            const Factor f = factors[t];
            const int p = (int)f.rows, q = (int)f.cols, dr = (int)f.right_stride, dl = (int)f.left_stride;
            const int64_t want = f.rows*f.cols+f.rows*b.cols;
            if (want > size) {
                free(space);
                if (!(space = (Z*)malloc(sizeof(Z)*(size_t)(size = want)))) {
                    __atomic_store_n(next, count, __ATOMIC_RELAXED);
                    return 2;
                }
            }
            for (int64_t j = 0; j < p; j++) {
                const Z *restrict g = f.g+p-1-j; Z *restrict to = space+j*q; const double a = f.l[j];
                for (int64_t k = 0; k < q; k++) {const double s = a*f.r[k]; to[k].re = s*g[k].re; to[k].im = s*g[k].im;}
            }
            if (!f.left) {
                multiply(l, p, cols, q, space, q, f.right, dr, b.target, stride, 1);
                continue;
            }
            Z *half = space+(size_t)p*q;
            memset(half, 0, sizeof(Z)*(size_t)p*cols);
            multiply(l, p, cols, q, space, q, f.right, dr, half, cols, 1);
            l->gemm("N", "T", &cols, &rows, &p, &ONE, half, &cols, f.left, &dl, &ONE, b.target, &stride);
        }
    }
    free(space);
    return 0;
}
