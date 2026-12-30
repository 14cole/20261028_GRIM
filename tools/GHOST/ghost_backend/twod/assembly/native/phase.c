/* Sums over the triangles of a body, each with the mean of exp(j k path) over its surface.
 *
 * ``path`` runs linearly between the values at the three corners. The PO Solver follows the same
 * formula in NumPy where this library is missing (_phase_integral in
 * GRIM_Backend/po/calculation/mesh_estimate.py).
 */
#include <math.h>
#include <stdint.h>
#if defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

#define BLOCK 128           /* triangles at a time, so that all of it stays in the fastest memory */
#define FARTHEST 1e6        /* a larger phase takes the sine and cosine of the C library */
#define WHOLE 6755399441055744.0    /* adding and subtracting it rounds to a whole number */

/* Sine and cosine of up to FARTHEST. The nearest multiple of pi comes off in three parts, the first
 * two of 33 bits, so that nothing is lost. Taylor's series does the rest, up to pi/2 either way. */
static inline __attribute__((always_inline)) void sine_cosine(double x, double *sine, double *cosine)
{
    double turns = (x * 0.31830988618379067154 + WHOLE) - WHOLE;
    double half = (turns * 0.5 + WHOLE) - WHOLE, odd = turns - 2.0 * half;
    double sign = 1.0 - 2.0 * odd * odd;
    double r = ((x - turns * 3.14159265346825122833e+00) - turns * 1.21542010126079195320e-10)
               - turns * 4.04453249759190126308e-21;
    double z = r * r;
    double s = -1.0/51090942171709440000.0, c = 1.0/2432902008176640000.0;
    s = s*z + 1.0/121645100408832000.0;
    s = s*z - 1.0/355687428096000.0;
    s = s*z + 1.0/1307674368000.0;
    s = s*z - 1.0/6227020800.0;
    s = s*z + 1.0/39916800.0;
    s = s*z - 1.0/362880.0;
    s = s*z + 1.0/5040.0;
    s = s*z - 1.0/120.0;
    s = s*z + 1.0/6.0;
    c = c*z - 1.0/6402373705728000.0;
    c = c*z + 1.0/20922789888000.0;
    c = c*z - 1.0/87178291200.0;
    c = c*z + 1.0/479001600.0;
    c = c*z - 1.0/3628800.0;
    c = c*z + 1.0/40320.0;
    c = c*z - 1.0/720.0;
    c = c*z + 1.0/24.0;
    c = c*z - 0.5;
    *sine = sign * (r - r*z*s);
    *cosine = sign * (1.0 + z*c);
}

/* The mean over each triangle, from the phases at its corners. */
static inline __attribute__((always_inline)) void means(
    int count, int far, const double *p0, const double *p1, const double *p2, double *real, double *imag)
{
    for (int i = 0; i < count; i++) {
        /* Start from the corner that puts the largest difference, y, in the divisor. */
        double a = p1[i] - p0[i], b = p2[i] - p0[i], c = p2[i] - p1[i];
        double ab = fabs(a), bb = fabs(b), cb = fabs(a - b);
        int second = cb > bb, third = ab > (second ? cb : bb);
        double base = second | third ? p1[i] : p0[i];
        double x = third ? c : second ? -a : a;
        double y = third ? -a : second ? c : b;
        double z = 0.5 * (x - y), h = 0.5 * x, sb, cs, sz, cz, sh, ch;
        if (far) {
            sb = sin(base); cs = cos(base); sz = sin(z); cz = cos(z); sh = sin(h); ch = cos(h);
        } else {
            sine_cosine(base, &sb, &cs); sine_cosine(z, &sz, &cz); sine_cosine(h, &sh, &ch);
        }
        /* exp(j z) sin(z) / z, with 1 at 0. */
        double by_z = z == 0.0 ? 1.0 : sz / (z == 0.0 ? 1.0 : z);
        double by_h = h == 0.0 ? 1.0 : sh / (h == 0.0 ? 1.0 : h);
        /* exp(j (y + z)), and y + z is 2 h - z. */
        double ct = ch*ch - sh*sh, st = 2.0*sh*ch;
        double re = by_z * (ct*cz + st*sz) - by_h * ch;
        double im = by_z * (st*cz - ct*sz) - by_h * sh;
        int flat = fabs(y) < 1e-3;
        double over = 1.0 / (flat ? 1.0 : y), swap = re;
        re = flat ? 0.5 - (x*x + x*y + y*y) / 24.0 : im * over;
        im = flat ? (x + y) / 6.0 : -swap * over;
        real[i] = 2.0 * (cs*re - sb*im);
        imag[i] = 2.0 * (cs*im + sb*re);
    }
}

/* For each wave number: the sum over all triangles that count for it.
 *
 * ``corners`` holds the path at the first, second and third corner of all triangles, and ``k`` the
 * wave numbers. ``order`` is the order of the frequencies, and triangle i counts for those in it from
 * first[i] up to the one before last[i]; without ``first`` for all. Those from number ``begin`` up to
 * the one before ``end`` are solved. ``weight`` holds ``values`` complex numbers for each triangle, or
 * for each triangle and frequency if ``own`` is 1. ``out`` receives that many for each frequency.
 */
EXPORT void ghost_phase_sums(
    int64_t triangles, const double *corners, int64_t frequencies, const double *k, const int64_t *order,
    const int64_t *first, const int64_t *last, int64_t begin, int64_t end, int64_t values, int own,
    const double *weight, double *out)
{
    double p0[BLOCK], p1[BLOCK], p2[BLOCK], real[BLOCK], imag[BLOCK];
    int64_t row[BLOCK], wide = own ? frequencies : 1;
    for (int64_t number = begin; number < end; number++) {
        int64_t column = order[number];
        double *total = out + 2 * values * column;
        for (int64_t v = 0; v < 2 * values; v++) total[v] = 0.0;
        for (int64_t next = 0; next < triangles;) {
            int count = 0, far = 0;
            if (first) {
                for (; next < triangles && count < BLOCK; next++) {
                    row[count] = next;
                    count += first[next] <= number && number < last[next];
                }
            } else {
                for (; next < triangles && count < BLOCK; next++) row[count++] = next;
            }
            for (int i = 0; i < count; i++) {
                p0[i] = k[column] * corners[row[i]];
                p1[i] = k[column] * corners[row[i] + triangles];
                p2[i] = k[column] * corners[row[i] + 2 * triangles];
            }
            /* Their differences are no larger than the sum. What is no number goes to the C library too. */
            for (int i = 0; i < count; i++) far |= !(fabs(p0[i]) + fabs(p1[i]) + fabs(p2[i]) < FARTHEST);
            if (far) means(count, 1, p0, p1, p2, real, imag);
            else means(count, 0, p0, p1, p2, real, imag);
            for (int64_t v = 0; v < values; v++) {
                double re = 0.0, im = 0.0;
                for (int i = 0; i < count; i++) {
                    const double *w = weight + 2 * (values * (wide * row[i] + (own ? column : 0)) + v);
                    re += w[0]*real[i] - w[1]*imag[i];
                    im += w[0]*imag[i] + w[1]*real[i];
                }
                total[2*v] += re;
                total[2*v + 1] += im;
            }
        }
    }
}
