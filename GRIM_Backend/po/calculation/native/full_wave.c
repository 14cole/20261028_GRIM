/* The matrix of the full-wave solver: triangles against triangles, a few of the first at a time.
 *
 * Follows "How it calculates" in GRIM_Backend/docs/FULL_WAVE.md. Time runs as exp(+j w t). The field
 * of a triangle with corners v at the point r is that of (r - v) / (2 area), which carries one ampere
 * over the side across from v. Lengths are in meters, impedances over that of free space.
 */
#include <cpuid.h>
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#if defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

#ifndef DIGEST
#define DIGEST ""       /* build.py sets it */
#endif

#define PI 3.14159265358979323846
#define TOUCH 1.15      /* centers nearer than this, per sum of the two radii: the static part exactly */
#define NEAR 2.6        /* and nearer than this: seven points in each triangle instead of three */

typedef struct {double corner[3][3], middle[3], own[3][3], along[3][3], out[3][3], normal[3], length[3], area, reach, third[3][3], weight;} Side;
typedef struct {double re, im;} Two;
/* What a triangle q sends to a triangle p, as means over both: u from the middle of p, w from that of q,
 * g the kernel exp(-jkR)/R, d its gradient at p. Only the first four without d. */
typedef struct {Two g, gw[3], gu[3], guw, gnuw, d[3], dxu[3], nd, ndu[3], nduu, ud;} Means;

#define A7 0.797426985353087322
#define B7 0.101286507323456339
#define C7 0.059715871789769820
#define D7 0.470142064105115090
const double SEVEN[7][4] = {{1/3., 1/3., 1/3., 0.225},
    {A7, B7, B7, 0.125939180544827153}, {B7, A7, B7, 0.125939180544827153}, {B7, B7, A7, 0.125939180544827153},
    {C7, D7, D7, 0.132394152788506181}, {D7, C7, D7, 0.132394152788506181}, {D7, D7, C7, 0.132394152788506181}};

static double dot(const double *a, const double *b) {return a[0]*b[0] + a[1]*b[1] + a[2]*b[2];}
static void cross(const double *a, const double *b, double *c)
{
    c[0] = a[1]*b[2] - a[2]*b[1]; c[1] = a[2]*b[0] - a[0]*b[2]; c[2] = a[0]*b[1] - a[1]*b[0];
}

static void prepare(const double *corners, double k, Side *s)
{
    double turn[3], a[3], b[3];
    memcpy(s->corner, corners, sizeof s->corner);
    for (int c = 0; c < 3; c++) {
        s->middle[c] = (s->corner[0][c] + s->corner[1][c] + s->corner[2][c]) / 3.0;
        a[c] = s->corner[1][c] - s->corner[0][c]; b[c] = s->corner[2][c] - s->corner[0][c];
    }
    cross(a, b, turn);
    double twice = sqrt(dot(turn, turn));
    s->area = 0.5 * twice; s->reach = 0.0;
    for (int c = 0; c < 3; c++) s->normal[c] = turn[c] / twice;
    for (int i = 0; i < 3; i++) {
        const double *from = s->corner[i], *to = s->corner[(i + 1) % 3];
        for (int c = 0; c < 3; c++) {s->own[i][c] = from[c] - s->middle[c]; s->along[i][c] = to[c] - from[c];}
        s->length[i] = sqrt(dot(s->along[i], s->along[i]));
        for (int c = 0; c < 3; c++) s->along[i][c] /= s->length[i];
        cross(s->along[i], s->normal, s->out[i]);
        double far = sqrt(dot(s->own[i], s->own[i]));
        if (far > s->reach) s->reach = far;
    }
    /* The three points lie half way to the corners, where a mean over the triangle is right up to the second
     * power. What a wave exp(j q r) gets wrong is then c (q h)^4. A little nearer to the middle and a little
     * lighter it is c h^4 (q^2 - k^2)^2, and so nothing for one that runs along the triangle. */
    const double c = -1/3840., kh2 = 0.5*k*k*(dot(s->own[0], s->own[0]) + dot(s->own[1], s->own[1]) + dot(s->own[2], s->own[2]));
    const double part = sqrt(0.25 + 12.0*c*kh2);
    s->weight = 1.0 + c*kh2*kh2;
    for (int i = 0; i < 3; i++) for (int j = 0; j < 3; j++) s->third[i][j] = part*s->own[i][j];
}

/* Means over the triangle of 1/R, of w/R and of the gradient of 1/R at the point r. */
static void still(const Side *s, const double *r, double *one, double *w, double *grad)
{
    double away[3], height, foot[3], sum = 0.0, angle = 0.0, lean[3] = {0, 0, 0}, pull[3] = {0, 0, 0};
    for (int c = 0; c < 3; c++) away[c] = r[c] - s->middle[c];
    height = dot(away, s->normal);
    for (int c = 0; c < 3; c++) foot[c] = away[c] - height * s->normal[c];
    double h = fabs(height), tiny = 1e-12 * s->reach;
    if (h < 1e-9 * s->reach) h = 0.0;
    for (int i = 0; i < 3; i++) {
        double to[3];
        for (int c = 0; c < 3; c++) to[c] = s->own[i][c] - foot[c];
        double beside = dot(to, s->out[i]), l0 = dot(to, s->along[i]), l1 = l0 + s->length[i];
        double near2 = beside*beside + h*h, r0 = sqrt(near2 + l0*l0), r1 = sqrt(near2 + l1*l1), f;
        if (near2 < tiny*tiny) {        /* on the line of this side */
            f = l0 > 0 ? log(l1/l0) : l1 < 0 ? log(l0/l1) : 0.0;
            if (l0 <= 0 && l1 >= 0) f = log(4.0 * fabs(l0*l1) / (tiny*tiny) + 1.0);
        } else f = l0 + l1 > 0 ? log((r1 + l1) / (r0 + l0)) : log((r0 - l0) / (r1 - l1));
        sum += beside * f;
        if (h > 0.0) angle += atan2(beside*l1, near2 + h*r1) - atan2(beside*l0, near2 + h*r0);
        double part = 0.5 * (near2*f + l1*r1 - l0*r0);
        for (int c = 0; c < 3; c++) {lean[c] += part * s->out[i][c]; pull[c] -= f * s->out[i][c];}
    }
    *one = (sum - h*angle) / s->area;
    for (int c = 0; c < 3; c++) {
        w[c] = lean[c]/s->area + foot[c] * *one;
        grad[c] = (pull[c] - (height > 0 ? angle : -angle) * s->normal[c]) / s->area;
    }
}

/* What q sends to one point r: means over q of g, g w and d. ``exact`` takes out the static part. */
static void sent(const Side *q, const double *r, double k, int exact, Two *g, Two *gw, Two *d)
{
    memset(g, 0, sizeof *g); memset(gw, 0, 3 * sizeof *gw); memset(d, 0, 3 * sizeof *d);
    for (int b = 0; b < 7; b++) {
        const double *at = SEVEN[b]; double w[3], x[3];
        for (int c = 0; c < 3; c++) {
            w[c] = at[0]*q->own[0][c] + at[1]*q->own[1][c] + at[2]*q->own[2][c];
            x[c] = r[c] - q->middle[c] - w[c];
        }
        double R2 = dot(x, x), R = sqrt(R2), t = k*R, co = cos(t), si = sin(t), gr, gi, dr, di;
        if (exact && t < 1e-3) {        /* the first terms, where the difference would lose its digits */
            gr = -0.5*k*t; gi = -k; dr = R > 0 ? -0.5*k*k/R : 0.0; di = k*k*k/3.0;
        } else {
            gr = (co - exact) / R; gi = -si / R;
            dr = -((co + t*si) - exact) / (R2*R); di = -(t*co - si) / (R2*R);
        }
        gr *= at[3]; gi *= at[3]; dr *= at[3]; di *= at[3];
        g->re += gr; g->im += gi;
        for (int c = 0; c < 3; c++) {
            gw[c].re += gr*w[c]; gw[c].im += gi*w[c]; d[c].re += dr*x[c]; d[c].im += di*x[c];
        }
    }
    if (exact) {
        double one, w[3], grad[3];
        still(q, r, &one, w, grad);
        g->re += one;
        for (int c = 0; c < 3; c++) {gw[c].re += w[c]; d[c].re += grad[c];}
    }
}

static void add(Means *m, const Side *p, const double *u, double weight, const Two *g, const Two *gw, const Two *d)
{
#define EACH(part) do { \
        double G = weight*g->part, W[3] = {weight*gw[0].part, weight*gw[1].part, weight*gw[2].part}; \
        m->g.part += G; m->guw.part += dot(W, u); \
        for (int c = 0; c < 3; c++) {m->gw[c].part += W[c]; m->gu[c].part += G*u[c];} } while (0)
    EACH(re); EACH(im);
#undef EACH
    if (!d) return;
    double nu[3], u2 = dot(u, u);
    cross(p->normal, u, nu);
#define EACH(part) do { \
        double W[3] = {weight*gw[0].part, weight*gw[1].part, weight*gw[2].part}; \
        double D[3] = {weight*d[0].part, weight*d[1].part, weight*d[2].part}, T[3], nD = dot(p->normal, D); \
        cross(D, u, T); \
        m->gnuw.part += dot(W, nu); m->nd.part += nD; m->nduu.part += nD*u2; m->ud.part += dot(u, D); \
        for (int c = 0; c < 3; c++) {m->d[c].part += D[c]; m->dxu[c].part += T[c]; m->ndu[c].part += nD*u[c];} } while (0)
    EACH(re); EACH(im);
#undef EACH
}

static double square[64][4];    /* points for a triangle that touches the other, denser at its sides */
static int squares = 0;

EXPORT void fw_points(const double *points, int count)
{
    memcpy(square, points, (size_t)count * sizeof *square); squares = count;
}

static void near_means(const Side *p, const Side *q, double k, int exact, Means *m)
{
    const double (*rule)[4] = exact ? (const double (*)[4])square : SEVEN;
    int count = exact ? squares : 7;
    memset(m, 0, sizeof *m);
    for (int a = 0; a < count; a++) {
        double u[3], r[3]; Two g, gw[3], d[3];
        for (int c = 0; c < 3; c++) {
            u[c] = rule[a][0]*p->own[0][c] + rule[a][1]*p->own[1][c] + rule[a][2]*p->own[2][c];
            r[c] = p->middle[c] + u[c];
        }
        sent(q, r, k, exact, &g, gw, d);
        add(m, p, u, rule[a][3], &g, gw, d);
    }
}

#define DOT(x, y, part) (x[0].part*y[0] + x[1].part*y[1] + x[2].part*y[2])
/* The electric operator of a pair, for the three currents of each. */
static void electric_of(const Side *p, const Side *q, const Means *m, double k, Two E[3][3])
{
    const double share = k / (4.0*PI), k2 = 1.0/(k*k);
#define EACH(part, to, sign) do { \
        for (int i = 0; i < 3; i++) { \
            const double *a = p->own[i], first = m->guw.part - DOT(m->gw, a, part); double left[3]; \
            for (int c = 0; c < 3; c++) left[c] = a[c]*m->g.part - m->gu[c].part; \
            for (int j = 0; j < 3; j++) E[i][j].to = sign*share*(0.25*(first + dot(left, q->own[j])) - k2*m->g.part); \
        } } while (0)
    EACH(re, im, 1); EACH(im, re, -1);                  /* times j k */
#undef EACH
}

/* And the magnetic one H. */
static void magnetic_of(const Side *p, const Side *q, const Means *m, int i, int j, Two *H)
{
    const double *a = p->own[i], share = 1.0 / (4.0*PI); double from_p[3], less[3], over[3];
    for (int c = 0; c < 3; c++) {from_p[c] = q->corner[j][c] - p->middle[c]; less[c] = from_p[c] - a[c];}
    cross(from_p, a, over);
#define EACH(part) H->part = 0.25*share*(DOT(m->dxu, less, part) + DOT(m->d, over, part))
    EACH(re); EACH(im);
#undef EACH
}

/* Both turned by the normal of p. */
static void turned_of(const Side *p, const Side *q, const Means *m, double k, int i, int j, Two *NE, Two *NH)
{
    const double *a = p->own[i], *b = q->own[j], *n = p->normal, share = 1.0 / (4.0*PI), k2 = 1.0/(k*k);
    double from_p[3], na[3], nb[3], hang;
    for (int c = 0; c < 3; c++) from_p[c] = q->corner[j][c] - p->middle[c];
    cross(n, a, na); cross(b, n, nb);                   /* (n x u) b = u (b x n) */
    hang = dot(n, from_p);
#define EACH(part, turned) do { \
        turned = 0.25*(m->gnuw.part - DOT(m->gu, nb, part) - DOT(m->gw, na, part) + dot(na, b)*m->g.part) \
                 - 0.5*k2*(DOT(m->dxu, n, part) + DOT(m->d, na, part)); \
        NH->part = 0.25*share*(m->nduu.part - DOT(m->ndu, a, part) - DOT(m->ndu, from_p, part) + dot(a, from_p)*m->nd.part \
                   + hang*(m->ud.part - DOT(m->d, a, part))); \
    } while (0)
    double tr, ti;
    EACH(re, tr); EACH(im, ti);
#undef EACH
    NE->re = -k*share*ti; NE->im = k*share*tr;          /* times j k */
}

typedef void (*Far)(const double *, const double *, int64_t, double, double *);

/* g, g w, and d at the point r from every source point, three for each triangle, as sums over the three:
 * out has 14 rows of ``count``: g, g w (3), d (3), each real and imaginary. Without d it has the first 8. */
#define KERNEL \
            double dx = r[0] - x[q], dy = r[1] - y[q], dz = r[2] - z[q]; \
            double R = sqrt(dx*dx + dy*dy + dz*dz), over = 1.0/R, t = k*R; \
            double turns = t*(0.5/PI) + 6755399441055744.0; turns -= 6755399441055744.0; \
            double s = 0.5*(t - turns*(2.0*PI)), s2 = s*s; \
            double si = s*(1 + s2*(-1/6. + s2*(1/120. + s2*(-1/5040. + s2*(1/362880. + s2*(-1/39916800. + s2/6227020800.)))))); \
            double co = 1 + s2*(-1/2. + s2*(1/24. + s2*(-1/720. + s2*(1/40320. + s2*(-1/3628800. + s2*(1/479001600. - s2/87178291200.)))))); \
            double S = 2*si*co, C = 1 - 2*si*si, gr = C*over, gi = -S*over; \
            o[q] += gr; o[q+n] += gi; \
            o[q+2*n] += gr*u[q]; o[q+3*n] += gi*u[q]; o[q+4*n] += gr*v[q]; o[q+5*n] += gi*v[q]; \
            o[q+6*n] += gr*w[q]; o[q+7*n] += gi*w[q];
#define GRADIENT \
            double o2 = over*over, dr = -(C + t*S)*o2*over, di = -(t*C - S)*o2*over; \
            o[q+8*n] += dr*dx; o[q+9*n] += di*dx; o[q+10*n] += dr*dy; o[q+11*n] += di*dy; \
            o[q+12*n] += dr*dz; o[q+13*n] += di*dz;
#define DEFINE_FAR(name, how, rows, MORE) \
how static void name(const double *r, const double *points, int64_t count, double k, double *restrict out) \
{ \
    memset(out, 0, (size_t)(rows*count) * sizeof *out); \
    for (int b = 0; b < 3; b++) { \
        const double *restrict x = points + 6*b*count, *restrict y = x + count, *restrict z = y + count; \
        const double *restrict u = z + count, *restrict v = u + count, *restrict w = v + count; \
        double *restrict o = out; const int64_t n = count; \
        for (int64_t q = 0; q < n; q++) {KERNEL MORE} \
    } \
}
#define WIDE __attribute__((target("avx2,fma")))
DEFINE_FAR(far_plain, , 8, )
DEFINE_FAR(far_wide, WIDE, 8, )
DEFINE_FAR(both_plain, , 14, GRADIENT)
DEFINE_FAR(both_wide, WIDE, 14, GRADIENT)

/* Four numbers at once where the processor and the system have it. */
static Far far_of_this_machine(int gradient)
{
    unsigned a, b, c, d, low, high;
    Far plain = gradient ? both_plain : far_plain, wide = gradient ? both_wide : far_wide;
    if (!__get_cpuid(1, &a, &b, &c, &d) || (~c & (1u << 12 | 1u << 27 | 1u << 28))) return plain;
    __asm__ volatile ("xgetbv" : "=a"(low), "=d"(high) : "c"(0));
    if ((low & 6) != 6 || !__get_cpuid_count(7, 0, &a, &b, &c, &d) || !(b & 1u << 5)) return plain;
    return wide;
}

typedef struct {float re, im;} Single;
static void put(Single *row, int column, int sign, double re, double im)
{
    row[column].re += (float)(sign * re); row[column].im += (float)(sign * im);
}

/* Rows of the matrix.
 *
 * corners (count, 3, 3); electric and magnetic (count, 3): the unknown across from each corner, plus 1 and
 * with its sign, or 0 for none; magnetic may be NULL. coat (count, 3, 2): z y/(z + y), 1/(z + y) and
 * (y - z)/(2 (z + y)) of a coated triangle, whose skin has the impedance z outside and y inside, or zeros on
 * bare metal; it may be NULL. beside (count, 7): how far outside its seven points the skin lies that the
 * triangle stands for; it may be NULL. row_e and row_m (some, 3): where a row goes in ``out`` (rows, columns),
 * or -1. With ``turned`` the rows are those of the turned magnetic equation, which holds on bare metal.
 */
EXPORT int fw_rows(const double *corners, int64_t count, const int32_t *electric, const int32_t *magnetic,
                   const double *coat, const double *beside, const int64_t *wanted, int64_t some, const int32_t *row_e,
                   const int32_t *row_m, int64_t columns, double k, int turned, Single *out)
{
    const int gradient = magnetic || turned; const int64_t parts = gradient ? 14 : 8;
    Side *sides = malloc((size_t)count * sizeof *sides);
    double *points = malloc((size_t)(18*count) * sizeof *points), *found = malloc((size_t)(3*parts*count) * sizeof *found);
    if (!sides || !points || !found) {free(sides); free(points); free(found); return 1;}
    for (int64_t q = 0; q < count; q++) {
        Side *s = sides + q;
        prepare(corners + 9*q, k, s);
        for (int b = 0; b < 3; b++) for (int c = 0; c < 3; c++) {
            points[(6*b + c)*count + q] = s->middle[c] + s->third[b][c]; points[(6*b + 3 + c)*count + q] = s->third[b][c];
        }
    }
    Far far = far_of_this_machine(gradient);
    for (int64_t a = 0; a < some; a++) {
        const int64_t at = wanted[a];
        const Side *p = sides + at;
        const double *of = coat ? coat + 6*at : NULL;
        const int coated = of && (of[2] != 0.0 || of[3] != 0.0);
        for (int b = 0; b < 3; b++) {
            double r[3];
            for (int c = 0; c < 3; c++) r[c] = p->middle[c] + p->third[b][c];
            far(r, points, count, k, found + parts*b*count);
        }
        for (int64_t q = 0; q < count; q++) {
            const Side *s = sides + q;
            double x[3] = {p->middle[0] - s->middle[0], p->middle[1] - s->middle[1], p->middle[2] - s->middle[2]};
            double off = sqrt(dot(x, x)), size = p->reach + s->reach;
            Means m; Two E[3][3];
            if (off < NEAR*size) near_means(p, s, k, off < TOUCH*size, &m);
            else {
                memset(&m, 0, sizeof m);
                for (int b = 0; b < 3; b++) {
                    const double *f = found + parts*b*count + q; Two g = {f[0], f[count]}, gw[3], d[3];
                    for (int c = 0; c < 3; c++) {gw[c].re = f[(2 + 2*c)*count]; gw[c].im = f[(3 + 2*c)*count];}
                    if (gradient) for (int c = 0; c < 3; c++) {d[c].re = f[(8 + 2*c)*count]; d[c].im = f[(9 + 2*c)*count];}
                    add(&m, p, p->third[b], p->weight*s->weight/9., &g, gw, gradient ? d : NULL);
                }
            }
            if (!turned) electric_of(p, s, &m, k, E);
            for (int i = 0; i < 3; i++) {
                const int re = row_e[3*a + i], rm = row_m ? row_m[3*a + i] : -1, se = electric[3*at + i] < 0 ? -1 : 1;
                if (re < 0 && rm < 0) continue;
                for (int j = 0; j < 3; j++) {
                    const int ce = electric[3*q + j], cm = magnetic ? magnetic[3*q + j] : 0, je = ce < 0 ? -1 : 1, jm = cm < 0 ? -1 : 1;
                    double same = 0.0, turn = 0.0;  /* of the two currents, and of one turned by the normal */
                    if (at == q) {
                        double all = 0.0, nb[3];
                        for (int c = 0; c < 3; c++) all += dot(p->own[c], p->own[c]);
                        same = (all/12.0 + dot(p->own[i], p->own[j])) / (4.0*p->area);
                        cross(p->normal, p->own[j], nb);
                        turn = dot(p->own[i], nb) / (4.0*p->area);
                        /* The skin lies further out by h. To first order that is as if the triangle had the
                         * reactance of so much air, for the current and for its charge. */
                        for (int b = 0; b < 7 && beside && !turned; b++) {
                            double u[2][3];
                            for (int c = 0; c < 3; c++) {
                                const double w = SEVEN[b][0]*p->own[0][c] + SEVEN[b][1]*p->own[1][c] + SEVEN[b][2]*p->own[2][c];
                                u[0][c] = w - p->own[i][c]; u[1][c] = w - p->own[j][c];
                            }
                            E[i][j].im -= k*SEVEN[b][3]*beside[7*at + b]*(0.25*dot(u[0], u[1]) - 1.0/(k*k)) / p->area;
                        }
                    }
                    if (turned) {
                        Two NE, NH;
                        turned_of(p, s, &m, k, i, j, &NE, &NH);
                        Single *row = out + (int64_t)re*columns;
                        if (ce) put(row, abs(ce) - 1, se*je, 0.5*same + NH.re, NH.im);
                        if (cm) put(row, abs(cm) - 1, se*jm, -NE.re, -NE.im);
                        continue;
                    }
                    Two H = {0.0, 0.0};
                    if (cm || rm >= 0) magnetic_of(p, s, &m, i, j, &H);
                    const double zr = coated ? of[0]*same : 0.0, zi = coated ? of[1]*same : 0.0;
                    const double cr = coated ? of[4]*turn : 0.0, ci = coated ? of[5]*turn : 0.0;
                    if (re >= 0) {
                        Single *row = out + (int64_t)re*columns;
                        if (ce) put(row, abs(ce) - 1, se*je, E[i][j].re + zr, E[i][j].im + zi);
                        if (cm) put(row, abs(cm) - 1, se*jm, H.re - cr, H.im - ci);
                    }
                    if (rm >= 0) {
                        const int sm = magnetic[3*at + i] < 0 ? -1 : 1;
                        Single *row = out + (int64_t)rm*columns;
                        if (ce) put(row, abs(ce) - 1, sm*je, -H.re - cr, -H.im - ci);
                        if (cm) put(row, abs(cm) - 1, sm*jm, E[i][j].re + (coated ? of[2]*same : 0.0),
                                    E[i][j].im + (coated ? of[3]*same : 0.0));
                    }
                }
            }
        }
    }
    free(sides); free(points); free(found);
    return 0;
}

/* What each unknown takes from a wave from each look, first those with V and then those with H: the right side
 * of its row. d, v, h (looks, 3): toward the radar, and the two polarizations. out (2 looks, columns).
 */
EXPORT void fw_waves(const double *corners, int64_t count, const int32_t *electric, const int32_t *magnetic,
                     const double *d, const double *v, const double *h, int64_t looks, int64_t columns, double k,
                     int turned, Two *out)
{
    for (int64_t q = 0; q < count; q++) {
        Side s; prepare(corners + 9*q, k, &s);
        for (int64_t l = 0; l < looks; l++) {
            const double *dir = d + 3*l, *pol[2] = {v + 3*l, h + 3*l};
            double sum[2][4] = {{0}};       /* mean of the wave, and before it that of the wave times u */
            for (int a = 0; a < 7; a++) {
                double u[3], r[3];
                for (int c = 0; c < 3; c++) {
                    u[c] = SEVEN[a][0]*s.own[0][c] + SEVEN[a][1]*s.own[1][c] + SEVEN[a][2]*s.own[2][c];
                    r[c] = s.middle[c] + u[c];
                }
                double t = k*dot(dir, r), wave[2] = {SEVEN[a][3]*cos(t), SEVEN[a][3]*sin(t)};
                for (int part = 0; part < 2; part++) {
                    sum[part][3] += wave[part];
                    for (int c = 0; c < 3; c++) sum[part][c] += wave[part]*u[c];
                }
            }
            for (int e = 0; e < 2; e++) {
                double magnet[3], aside[3]; const double *along = pol[e];
                cross(pol[e], dir, magnet);     /* of a wave that runs along -d */
                if (turned) {cross(s.normal, magnet, aside); along = aside;}        /* f (n x H) = -(n x f) H */
                for (int i = 0; i < 3; i++) for (int m = 0; m < 2; m++) {
                    const int column = !m ? electric[3*q + i] : magnetic ? magnetic[3*q + i] : 0;
                    if (!column) continue;
                    Two *to = out + (e*looks + l)*columns + abs(column) - 1; double got[2], f[3];
                    for (int part = 0; part < 2; part++) {      /* mean of the current times the wave */
                        for (int c = 0; c < 3; c++) f[c] = 0.5*(sum[part][c] - s.own[i][c]*sum[part][3]);
                        got[part] = (column < 0 ? -1.0 : 1.0)*dot(f, m ? magnet : along);
                    }
                    to->re += got[0]; to->im += got[1];
                }
            }
        }
    }
}

/* Which sources this library was built from. */
EXPORT const char *fw_sources(void)
{
    return DIGEST;
}
