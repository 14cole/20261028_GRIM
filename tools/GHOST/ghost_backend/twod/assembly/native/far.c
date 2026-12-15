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
#define STRIP_LIMIT 8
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
    #define EVAL(N) do { \
        __m256d u[N], v[N]; \
        for (int j=0; j<(N); ++j) { \
            u[j] = _mm256_set1_pd(x[j]); \
            v[j] = _mm256_loadu_pd(base[j]+48); \
        } \
        for (int d=11; d>=0; --d) \
            for (int j=0; j<(N); ++j) \
                v[j] = _mm256_add_pd(_mm256_mul_pd(v[j], u[j]), _mm256_loadu_pd(base[j]+4*d)); \
        for (int j=0; j<(N); ++j) _mm256_storeu_pd(points[j].value, v[j]); \
    } while (0)
    switch (q) {
        case 5: EVAL(5); break;
        case 6: EVAL(6); break;
        case 7: EVAL(7); break;
        case 8: EVAL(8); break;
        default: return 0;
    }
    #undef EVAL
    return 1;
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
    int vector = degree == 12 && q >= 5 && q <= STRIP_LIMIT && GHOST_HAS_AVX();
#endif
    int64_t plane = mb * nb;
    for (int64_t i = 0; i < mb; ++i) {
        const double *on = obs_norm + 2 * i;
        int hint = -1;
        for (int64_t j = 0; j < nb; ++j) {
            int64_t pair = i * nb + j;
            if (!far[pair]) continue;
            const double *sn = src_norm + 2 * j;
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
