/* Element integrals of the fast multipole operator (ghost_backend/fmm/nearfield.py):
 * near-field coefficients and the expansions of the leaves.
 *
 * ghost_fmm_nearfield. Each unordered pair of straight elements is integrated once per medium. The
 * results are summed by basis function first, and those sums then serve both
 * polarizations and both blocks that couple the two clusters. With
 * G = i/4 H0(kr) and hat (or P2, P3) functions a, b the integrals are
 *
 *     S = a b G,   K = a b dG/dny,   T = a b dG/dnx,   W = k^2 nx.ny S - a' b' G,
 *
 * where W is the hypersingular operator after integration by parts. Rows and
 * columns combine them with their own trace, flux, charge and dipole weights.
 *
 * Separated elements use tensor Gauss rules whose order follows from the gap.
 * Closer ones are bisected until such a rule suffices. Where the gap is short
 * against both, t = foot+d sinh(u) takes the near pole out of either integral,
 * so that the cost grows with the logarithm of 1/gap only. Elements that share an
 * endpoint use Duffy's transform with a Gauss rule for the logarithm, and an
 * element with itself reduces to one integral over the distance.
 *
 * ghost_fmm_expansions. A leaf radiates and receives through the moments
 *
 *     A = a J_m(k rho) exp(i m theta),   B = a d/dn of the same,   m = -p..p,
 *
 * about its centre. One set of moments serves both polarizations, and rows and
 * columns alike: J_m exp(-i m theta) is (-1)^m times moment -m.
 *
 * Threads enter either function together and take tasks from a counter.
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
typedef double V8 __attribute__((vector_size(64)));      /* the compiler splits these where it must */

enum {TERMS = 18, SHORT = 13, DEGREE = 15, WIDTH = 4, LANES = 8, SPAN = 2};
enum {POINTS = 24, USUAL = 16, REFUSED = USUAL+1};     /* longest rule, longest one for a part that can be split, its failure */
enum {SIDE = 16};                                       /* points per step for elements side by side, less ``extra`` */
#define STEP 1.8                                        /* and the longest step: 1e-14 up to |k| L = LONGEST */
#define BESIDE .35                                      /* gap over the shorter length from which ``bisect`` is as fast */
#define LONGEST 6.0                                     /* largest |k| r of the full series: two elements in line of |k| L = 3 */

typedef struct {
    double k_re, k_im;
    double near;                  /* below this distance the logarithmic series is used */
    double inverse;               /* table intervals per metre */
    double cut;                   /* attenuated beyond recognition from this gap on */
    int64_t intervals;            /* each overlaps the next, so that a row of points fits one of them */
    const double *table;          /* interval x power x (G, h/r) */
    double a[TERMS][2], b[TERMS][2], c[TERMS][2], d[TERMS][2];  /* G = a ln r + b, h/r = -1/(2 pi r^2) + c ln r + d */
} Medium;

typedef struct {int64_t function, row; Z weight;} Item;

typedef struct {                  /* what reaches each cluster, in one medium */
    const int64_t *start;         /* cluster -> first slot */
    const int64_t *element;       /* slot -> element */
    const int64_t *function;      /* slot x basis function -> position among the cluster's functions, or -1 */
    const int64_t *functions;     /* cluster -> how many functions */
    const int64_t *items[8];      /* (polarization, trace flux charge dipole): cluster -> first item */
    const Item *item[8];
} Reach;

typedef struct {
    int64_t width, media, polarizations, tasks;
    const double *p0, *p1, *normal, *length;     /* elements */
    const double *polynomial;                    /* basis function x ascending power */
    const double *slope;                         /* the same for its derivative */
    const double *nodes, *weights;               /* Gauss rules, by order x POINTS */
    const double *log_nodes, *log_weights;       /* the same for the weight -ln x */
    const Medium *medium;
    const Reach *reach;
    const int64_t *task;                         /* cluster of the rows, cluster of the columns */
    void *const *target;                         /* task x polarization x (direct, transposed) */
    const int64_t *stride;
    double tolerance;                            /* -ln of the relative quadrature error */
    int64_t extra;                               /* Gauss points beyond those that the tolerance asks for */
    int64_t swapped;                             /* integrate each pair of elements in the opposite order */
} Job;

typedef struct {double s[WIDTH][WIDTH][2], k[WIDTH][WIDTH][2], t[WIDTH][WIDTH][2], w[WIDTH][WIDTH][2];} Pair;
typedef struct {double x, y, ex, ey, nx, ny, length;} Panel;    /* start, edge, normal */

static inline double square(double a) {return a*a;}

static inline void series(const double c[TERMS][2], int terms, double x, double *re, double *im)
{
    double p = c[terms-1][0], q = c[terms-1][1];
    for (int i = terms-2; i >= 0; i--) {p = p*x+c[i][0]; q = q*x+c[i][1];}
    *re = p; *im = q;
}

/* (G, h/r) at one distance, as four numbers. */
static void kernel(const Medium *m, double r, double *v)
{
    if (r < m->near) {
        const double x = square(r/m->near), l = log(r);
        double p[2], q[2];
        series(m->a, SHORT, x, p, p+1); series(m->b, SHORT, x, q, q+1);
        v[0] = p[0]*l+q[0]; v[1] = p[1]*l+q[1];
        series(m->c, SHORT, x, p, p+1); series(m->d, SHORT, x, q, q+1);
        v[2] = p[0]*l+q[0]-.15915494309189533577/(r*r); v[3] = p[1]*l+q[1];
        return;
    }
    const double t = r*m->inverse;
    int64_t i = (int64_t)t;
    if (i >= m->intervals) i = m->intervals-1;
    const double f = t-(double)(i+SPAN/2), *c = m->table+i*(DEGREE+1)*4;
    for (int z = 0; z < 4; z++) v[z] = c[DEGREE*4+z];
    for (int j = DEGREE-1; j >= 0; j--) for (int z = 0; z < 4; z++) v[z] = v[z]*f+c[4*j+z];
}

static inline V8 all(double a) {return (V8){a, a, a, a, a, a, a, a};}

static inline V8 logarithm(V8 x)
{
    typedef int64_t I8 __attribute__((vector_size(64)));
    const I8 bits = (I8)x, half = bits-0x3fe6a09e667f3bcdLL;            /* split at sqrt(1/2) */
    const I8 e = half >> 52, whole = bits-(e << 52);
    const V8 y = (V8)whole, exponent = (V8)(e+0x4338000000000000LL)-all(6755399441055744.);
    const V8 s = (y-1)/(y+1), z = s*s;
    V8 p = all(1./21);
    for (int k = 19; k > 0; k -= 2) p = p*z+all(1./k);
    return exponent*.69314718055994530942+2*s*p;
}

/* The same for eight distances. */
static inline __attribute__((always_inline)) void kernels(const Medium *m, const V8 r, V8 *v)
{
    double low = r[0], high = r[0];
    for (int i = 1; i < LANES; i++) {low = r[i] < low ? r[i] : low; high = r[i] > high ? r[i] : high;}
    if (low >= m->near) {
        const double first = low*m->inverse;
        int64_t i = (int64_t)first;
        if (i < m->intervals && high*m->inverse-(double)i <= SPAN) {
            const V8 f = r*m->inverse-all((double)(i+SPAN/2));
            const double *c = m->table+i*(DEGREE+1)*4;
            V8 a = all(c[4*DEGREE]), b = all(c[4*DEGREE+1]), d = all(c[4*DEGREE+2]), e = all(c[4*DEGREE+3]);
            for (int j = DEGREE-1; j >= 0; j--) {
                a = a*f+c[4*j]; b = b*f+c[4*j+1]; d = d*f+c[4*j+2]; e = e*f+c[4*j+3];
            }
            v[0] = a; v[1] = b; v[2] = d; v[3] = e;
            return;
        }
    } else if (high < m->near) {
        const V8 q = r/m->near, x = q*q, l = logarithm(r);
#define SERIES(name, z) ({V8 p_ = all(m->name[SHORT-1][z]); for (int i_ = SHORT-2; i_ >= 0; i_--) p_ = p_*x+m->name[i_][z]; p_;})
        v[0] = SERIES(a, 0)*l+SERIES(b, 0); v[1] = SERIES(a, 1)*l+SERIES(b, 1);
        v[2] = SERIES(c, 0)*l+SERIES(d, 0)-.15915494309189533577/(r*r); v[3] = SERIES(c, 1)*l+SERIES(d, 1);
        return;
    }
    for (int i = 0; i < LANES; i++) {
        double w[4];
        kernel(m, r[i], w);
        for (int z = 0; z < 4; z++) v[z][i] = w[z];
    }
}

static inline void basis(const double *polynomial, int width, double t, double *value)
{
    for (int a = 0; a < width; a++) {
        const double *c = polynomial+a*width;
        double v = c[width-1];
        for (int i = width-2; i >= 0; i--) v = v*t+c[i];
        value[a] = v;
    }
}

/* Tensor rule on parts [s0, s0+s1] x [t0, t0+t1] of two elements; adds to o (o->w holds a' b' G only). */
static inline __attribute__((always_inline)) void tensor(
    const Job *j, const Medium *m, const Panel *e, const Panel *f, int qe, int qf,
    double s0, double s1, double t0, double t1, Pair *o, const int width)
{
    const double *xe = j->nodes+qe*POINTS, *we = j->weights+qe*POINTS;
    /* From one start to the other first: near a sharp corner the elements are far smaller than their coordinates. */
    const double ox = e->x-f->x, oy = e->y-f->y;
    for (int start = 0; start < qf; start += LANES) {
        const double *xf = j->nodes+qf*POINTS+start, *wf = j->weights+qf*POINTS+start;
        const int count = qf-start < LANES ? qf-start : LANES;
        V8 t, c, vf[WIDTH], df[WIDTH], sum[WIDTH][8];
        for (int h = 0; h < LANES; h++) {t[h] = h < count ? xf[h] : xf[count-1]; c[h] = h < count ? wf[h] : 0;}
        t = t0+t1*t; c = c*t1;
        for (int b = 0; b < width; b++) {
            const double *p = j->polynomial+b*width, *d = j->slope+b*width;
            V8 v = all(p[width-1]), w = all(d[width-1]);
            for (int i = width-2; i >= 0; i--) {v = v*t+p[i]; w = w*t+d[i];}
            vf[b] = v*c*f->length; df[b] = w*c;
        }
        const V8 fx = t*f->ex, fy = t*f->ey;
        for (int a = 0; a < width; a++) for (int z = 0; z < 8; z++) sum[a][z] = all(0);
        for (int g = 0; g < qe; g++) {
            const double s = s0+s1*xe[g], w = we[g]*s1;
            double ve[WIDTH], de[WIDTH];
            basis(j->polynomial, width, s, ve); basis(j->slope, width, s, de);
            const V8 dx = ox+s*e->ex-fx, dy = oy+s*e->ey-fy, square_ = dx*dx+dy*dy;
            V8 r, v[4];
            for (int h = 0; h < LANES; h++) r[h] = sqrt(square_[h]);
            kernels(m, r, v);
            const V8 ky = dx*f->nx+dy*f->ny, kx = -(dx*e->nx+dy*e->ny);
            for (int a = 0; a < width; a++) {
                const double p = ve[a]*w*e->length, d = de[a]*w;
                const V8 one = v[2]*p, two = v[3]*p;
                sum[a][0] += v[0]*p; sum[a][1] += v[1]*p; sum[a][2] += one*ky; sum[a][3] += two*ky;
                sum[a][4] += one*kx; sum[a][5] += two*kx; sum[a][6] += v[0]*d; sum[a][7] += v[1]*d;
            }
        }
        for (int a = 0; a < width; a++) for (int b = 0; b < width; b++) {
            double total[8];
            for (int z = 0; z < 8; z++) {
                const V8 p = sum[a][z]*(z < 6 ? vf[b] : df[b]);
                total[z] = p[0]+p[1]+p[2]+p[3]+p[4]+p[5]+p[6]+p[7];
            }
            o->s[a][b][0] += total[0]; o->s[a][b][1] += total[1]; o->k[a][b][0] += total[2]; o->k[a][b][1] += total[3];
            o->t[a][b][0] += total[4]; o->t[a][b][1] += total[5]; o->w[a][b][0] += total[6]; o->w[a][b][1] += total[7];
        }
    }
}

static void apply_tensor(const Job *j, const Medium *m, const Panel *e, const Panel *f, int qe, int qf,
                         double s0, double s1, double t0, double t1, Pair *o)
{
    if (j->width == 2) tensor(j, m, e, f, qe, qf, s0, s1, t0, t1, o, 2);
    else if (j->width == 3) tensor(j, m, e, f, qe, qf, s0, s1, t0, t1, o, 3);
    else tensor(j, m, e, f, qe, qf, s0, s1, t0, t1, o, 4);
}

static double to_segment(double px, double py, double x, double y, double ex, double ey)
{
    double t = ((px-x)*ex+(py-y)*ey)/(ex*ex+ey*ey);
    t = t < 0 ? 0 : t > 1 ? 1 : t;
    return hypot(px-x-t*ex, py-y-t*ey);
}

/* Distance between two segments that do not cross. */
static double separation(const Panel *e, const Panel *f, double s0, double s1, double t0, double t1)
{
    const double ex = e->x+s0*e->ex, ey = e->y+s0*e->ey, ax = s1*e->ex, ay = s1*e->ey;
    const double fx = f->x+t0*f->ex, fy = f->y+t0*f->ey, bx = t1*f->ex, by = t1*f->ey;
    return fmin(fmin(to_segment(ex, ey, fx, fy, bx, by), to_segment(ex+ax, ey+ay, fx, fy, bx, by)),
                fmin(to_segment(fx, fy, ex, ey, ax, ay), to_segment(fx+bx, fy+by, ex, ey, ax, ay)));
}

/* Gauss points for a length seen from ``gap``: the kernel is analytic in the ellipse through a point above the middle. */
static int order_for(const Job *j, const Medium *m, double length, double gap)
{
    const double reach = asinh(2*gap/length), phase = .25*hypot(m->k_re, m->k_im)*length;
    double q = .5*(j->tolerance/reach+j->width);
    if (!(q < USUAL)) return REFUSED;
    int n = (int)ceil(q);
    if (n < 2) n = 2;
    for (; n < REFUSED; n++) {         /* the oscillation: phase^p/p! with p = 2n-width+1 */
        const double p = 2*n-j->width+1;
        if (p*log(phase)-lgamma(p+1) < -j->tolerance) return n+j->extra < REFUSED ? n+(int)j->extra : REFUSED;
    }
    return REFUSED;
}

static int bisect(const Job *j, const Medium *m, const Panel *e, const Panel *f, double s0, double s1,
                  double t0, double t1, Pair *o, int depth)
{
    const double gap = separation(e, f, s0, s1, t0, t1), le = s1*e->length, lf = t1*f->length;
    const int qe = order_for(j, m, le, gap), qf = order_for(j, m, lf, gap);
    if (qe < REFUSED && qf < REFUSED) {
        apply_tensor(j, m, e, f, qe, qf, s0, s1, t0, t1, o);
        return 0;
    }
    if (depth > 60) return 1;
    if (qe >= REFUSED && (qf < REFUSED || le >= lf))
        return bisect(j, m, e, f, s0, .5*s1, t0, t1, o, depth+1) || bisect(j, m, e, f, s0+.5*s1, .5*s1, t0, t1, o, depth+1);
    return bisect(j, m, e, f, s0, s1, t0, .5*t1, o, depth+1) || bisect(j, m, e, f, s0, s1, t0+.5*t1, .5*t1, o, depth+1);
}

/* Equal steps in u from one place of an element to another, for t = foot + scale sinh(u). */
typedef struct {double foot, scale, first, step; int steps;} Graded;

static Graded graded(double foot, double scale, double from, double to, double longest)
{
    Graded g = {foot, scale, asinh((from-foot)/scale), 0, 1};
    const double range = asinh((to-foot)/scale)-g.first;
    if (range > longest) g.steps = (int)ceil(range/longest);
    g.step = range/g.steps;
    return g;
}

/* The places at (step+x[i]) of a graded rule, relative to its foot, and dt/du. */
static inline void places(const Graded *g, int step, const double *grow, double *at, double *slope)
{
    const double e = exp(g->first+step*g->step);
    for (int i = 0; i < SIDE; i++) {
        const double up = .5*e*grow[i], down = .25/up;
        at[i] = g->scale*(up-down); slope[i] = g->scale*(up+down);
    }
}

/* Two elements side by side. ``bisect`` would need parts as short as the gap all along them. Here t = foot + d sinh(u)
 * about the nearest point, at the distance d, puts the poles of the inner integral at i pi/2 from the real axis whatever
 * the gap is, and steps of a fixed length in u reach the end after log(length/gap) of them. The inner integral is a smooth
 * function of the point on e but for the ends of f, which the same substitution treats in the outer one: each point of e
 * takes the end that is closer. All distances come from the offset between the lines, so that a small gap costs no digits. */
static inline __attribute__((always_inline)) int beside(
    const Job *j, const Medium *m, const Panel *e, const Panel *f, Pair *o, const int width)
{
    const int points = SIDE-(int)j->extra;                                           /* the rest of the tables is zero */
    const double *x = j->nodes+points*POINTS, *w = j->weights+points*POINTS, longest = STEP/(1+.125*j->extra);
    const double ee = e->ex*e->ex+e->ey*e->ey, ff = f->ex*f->ex+f->ey*f->ey, le = sqrt(ee), lf = sqrt(ff);
    const double ax = -e->ey/le, ay = e->ex/le, bx = -f->ey/lf, by = f->ex/lf;       /* normals to the left of each */
    const double side = bx*f->nx+by*f->ny, across = bx*e->nx+by*e->ny, along = f->ex*e->nx+f->ey*e->ny;
    double foot[2], offset[2], scale[2];                                               /* the ends of f, seen from e */
    for (int z = 0; z < 2; z++) {
        const double px = f->x-e->x+z*f->ex, py = f->y-e->y+z*f->ey;
        foot[z] = (px*e->ex+py*e->ey)/ee; offset[z] = px*ax+py*ay;
        scale[z] = hypot(offset[z]/le, fmax(0, fmax(-foot[z], foot[z]-1)));
        if (!(scale[z] > 0)) return 1;
    }
    /* e from its start to the point as far from one end of f as from the other, and on to its end */
    const double between = 2*(foot[1]-foot[0]), squares = (foot[1]-foot[0])*(foot[1]+foot[0])+(offset[1]-offset[0])*(offset[1]+offset[0])/ee;
    const int first = between ? between < 0 : squares < 0;
    double middle = between ? squares/between : 1;
    middle = fmin(1, fmax(0, middle));
    for (int part = 0; part < 2; part++) {
        const int z = part ? !first : first;
        const double from = part ? middle : 0, to = part ? 1 : middle;
        if (!(to > from)) continue;
        const Graded outer = graded(foot[z], scale[z], from, to, longest);
        double grow[SIDE], at[SIDE], slope[SIDE];
        for (int i = 0; i < SIDE; i++) grow[i] = exp(outer.step*x[i]);
        for (int p = 0; p < outer.steps; p++) {
            places(&outer, p, grow, at, slope);
            for (int g = 0; g < points; g++) {
                /* the point from that end of f, then its foot on f and its height above it */
                const double X = at[g]*e->ex-offset[z]*ax, Y = at[g]*e->ey-offset[z]*ay;
                const double t0 = z+(X*f->ex+Y*f->ey)/ff, height = X*bx+Y*by;
                const double close = hypot(height/lf, fmax(0, fmax(-t0, t0-1)));
                if (!(close > 0)) return 1;
                const Graded inner = graded(t0, close, 0, 1, longest);
                double more[SIDE], there[SIDE], rate[SIDE];
                for (int i = 0; i < SIDE; i++) more[i] = exp(inner.step*x[i]);
                V8 sum[WIDTH][8];
                for (int b = 0; b < width; b++) for (int n = 0; n < 8; n++) sum[b][n] = all(0);
                for (int q = 0; q < inner.steps; q++) {
                    places(&inner, q, more, there, rate);
                    for (int start = 0; start < SIDE; start += LANES) {
                        V8 shift, c, r, v[4];
                        for (int h = 0; h < LANES; h++) {shift[h] = there[start+h]; c[h] = w[start+h]*rate[start+h];}
                        const V8 square_ = height*height+shift*shift*ff, t = t0+shift, kx = shift*along-height*across;
                        for (int h = 0; h < LANES; h++) r[h] = sqrt(square_[h]);
                        kernels(m, r, v);
                        c *= inner.step;
                        for (int b = 0; b < width; b++) {
                            const double *y = j->polynomial+b*width, *d = j->slope+b*width;
                            V8 value = all(y[width-1]), change = all(d[width-1]);
                            for (int i = width-2; i >= 0; i--) {value = value*t+y[i]; change = change*t+d[i];}
                            value *= c; change *= c;
                            const V8 one = v[2]*value, two = v[3]*value;
                            sum[b][0] += v[0]*value; sum[b][1] += v[1]*value; sum[b][2] += one; sum[b][3] += two;
                            sum[b][4] += one*kx; sum[b][5] += two*kx; sum[b][6] += v[0]*change; sum[b][7] += v[1]*change;
                        }
                    }
                }
                const double s = foot[z]+at[g], c = w[g]*outer.step*slope[g];
                double ve[WIDTH], de[WIDTH];
                basis(j->polynomial, width, s, ve); basis(j->slope, width, s, de);
                for (int b = 0; b < width; b++) {
                    double total[8];
                    for (int n = 0; n < 8; n++) {
                        const V8 y = sum[b][n];
                        total[n] = y[0]+y[1]+y[2]+y[3]+y[4]+y[5]+y[6]+y[7];
                    }
                    for (int a = 0; a < width; a++) {
                        const double v = c*ve[a]*e->length*f->length, k = v*height*side, d = c*de[a];
                        o->s[a][b][0] += v*total[0]; o->s[a][b][1] += v*total[1]; o->k[a][b][0] += k*total[2]; o->k[a][b][1] += k*total[3];
                        o->t[a][b][0] += v*total[4]; o->t[a][b][1] += v*total[5]; o->w[a][b][0] += d*total[6]; o->w[a][b][1] += d*total[7];
                    }
                }
            }
        }
    }
    return 0;
}

static int apply_beside(const Job *j, const Medium *m, const Panel *e, const Panel *f, Pair *o)
{
    if (j->width == 2) return beside(j, m, e, f, o, 2);
    if (j->width == 3) return beside(j, m, e, f, o, 3);
    return beside(j, m, e, f, o, 4);
}

/* Points for a polynomial times the entire part of the kernel up to a distance of ``size``. */
static int smooth_order(const Job *j, const Medium *m, double size)
{
    const double phase = .5*hypot(m->k_re, m->k_im)*size;
    for (int n = (int)j->width+2; n < POINTS; n++) {
        const double p = 2*n-2*j->width-1;               /* the power that the functions and rho leave */
        if (p*log(phase)-2*lgamma(.5*p+1) < -j->tolerance) return n+(int)j->extra < POINTS ? n+(int)j->extra : POINTS;
    }                                                    /* terms (phase^2)^l/l!^2 */
    return POINTS;
}

/* Both parts of G and of h/r at r, without the logarithm and the pole. */
typedef struct {double a[2], b[2], c[2], d[2];} Split;
static inline Split split(const Medium *m, double r)
{
    Split p;
    const double x = square(r/m->near);
    series(m->a, TERMS, x, p.a, p.a+1); series(m->b, TERMS, x, p.b, p.b+1);
    series(m->c, TERMS, x, p.c, p.c+1); series(m->d, TERMS, x, p.d, p.d+1);
    return p;
}

static int itself(const Job *j, const Medium *m, const Panel *e, Pair *o)
{
    const int width = (int)j->width, inner = 5;
    const double l = log(e->length), *x = j->nodes+inner*POINTS, *w = j->weights+inner*POINTS;
    if (e->length*hypot(m->k_re, m->k_im) > LONGEST) return 1;
    const int q = smooth_order(j, m, e->length);
    for (int part = 0; part < 2; part++) for (int i = 0; i < q; i++) {
        const double u = (part ? j->log_nodes : j->nodes)[q*POINTS+i], c = part ? -j->log_weights[q*POINTS+i] : j->weights[q*POINTS+i];
        const Split p = split(m, u*e->length);
        const double re = part ? p.a[0] : p.a[0]*l+p.b[0], im = part ? p.a[1] : p.a[1]*l+p.b[1];
        for (int g = 0; g < inner; g++) {        /* the product of two functions at distance u */
            const double t = (1-u)*x[g], v = c*(1-u)*w[g];
            double a0[WIDTH], a1[WIDTH], d0[WIDTH], d1[WIDTH];
            basis(j->polynomial, width, t, a0); basis(j->polynomial, width, t+u, a1);
            basis(j->slope, width, t, d0); basis(j->slope, width, t+u, d1);
            for (int a = 0; a < width; a++) for (int b = 0; b < width; b++) {
                const double s = v*e->length*e->length*(a1[a]*a0[b]+a0[a]*a1[b]), d = v*(d1[a]*d0[b]+d0[a]*d1[b]);
                o->s[a][b][0] += s*re; o->s[a][b][1] += s*im; o->w[a][b][0] += d*re; o->w[a][b][1] += d*im;
            }
        }
    }
    return 0;
}

/* One half of Duffy's square: the leading element is at rho, the other at rho*eta, for eta in [h0, h0+h1]. */
static int wedge(const Job *j, const Medium *m, const Panel *e, const Panel *f, int es, int fs, int half,
                 double h0, double h1, Pair *o, int depth)
{
    const int width = (int)j->width;
    const double ux = es ? -e->ex : e->ex, uy = es ? -e->ey : e->ey, vx = fs ? -f->ex : f->ex, vy = fs ? -f->ey : f->ey;
    /* R(eta)^2 vanishes at a complex eta; the rule must see it from far enough. */
    const double lead = half ? f->length : e->length, other = half ? e->length : f->length, ratio = lead/other;
    const double cosine = (ux*vx+uy*vy)/(e->length*f->length), sine = sqrt(fmax(0, 1-cosine*cosine));
    const double zr = (ratio*cosine-h0-.5*h1)/(.5*h1), zi = ratio*sine/(.5*h1);
    const double far = hypot(zr+1, zi)+hypot(zr-1, zi), reach = log(.5*far+sqrt(fmax(0, .25*far*far-1)));
    const int q = (int)ceil(.5*(j->tolerance/reach+width))+1+(int)j->extra, n = smooth_order(j, m, e->length+f->length);
    if (!(j->tolerance/reach < 2*(USUAL-j->extra)-width-2)) {
        if (depth > 60) return 1;
        return wedge(j, m, e, f, es, fs, half, h0, .5*h1, o, depth+1) || wedge(j, m, e, f, es, fs, half, h0+.5*h1, .5*h1, o, depth+1);
    }
    for (int g = 0; g < q; g++) {
        const double eta = h0+h1*j->nodes[q*POINTS+g], ce = h1*j->weights[q*POINTS+g];
        const double se = half ? eta : 1, te = half ? 1 : eta;
        const double dx = se*ux-te*vx, dy = se*uy-te*vy, size = hypot(dx, dy), l = log(size);
        if (size*hypot(m->k_re, m->k_im) > LONGEST) return 1;
        const double ky = dx*f->nx+dy*f->ny, kx = -(dx*e->nx+dy*e->ny);
        for (int part = 0; part < 2; part++) for (int i = 0; i < n; i++) {
            const double rho = (part ? j->log_nodes : j->nodes)[n*POINTS+i], c = ce*(part ? -j->log_weights[n*POINTS+i] : j->weights[n*POINTS+i]);
            const Split p = split(m, rho*size);
            double green[2], normal[2];
            for (int z = 0; z < 2; z++) {
                green[z] = part ? p.a[z] : p.a[z]*l+p.b[z];
                normal[z] = part ? p.c[z] : p.c[z]*l+p.d[z];
            }
            /* times the Jacobian rho; the normal derivatives carry another rho from the distance */
            green[0] *= rho; green[1] *= rho; normal[0] *= rho*rho; normal[1] *= rho*rho;
            if (!part) normal[0] -= .15915494309189533577/(size*size);
            double ve[WIDTH], vf[WIDTH], de[WIDTH], df[WIDTH];
            const double s = es ? 1-rho*se : rho*se, t = fs ? 1-rho*te : rho*te;
            basis(j->polynomial, width, s, ve); basis(j->polynomial, width, t, vf);
            basis(j->slope, width, s, de); basis(j->slope, width, t, df);
            for (int a = 0; a < width; a++) for (int b = 0; b < width; b++) {
                const double v = c*e->length*f->length*ve[a]*vf[b], d = c*de[a]*df[b];
                for (int z = 0; z < 2; z++) {
                    o->s[a][b][z] += v*green[z]; o->w[a][b][z] += d*green[z];
                    o->k[a][b][z] += v*ky*normal[z]; o->t[a][b][z] += v*kx*normal[z];
                }
            }
        }
    }
    return 0;
}

static inline int same(double ax, double ay, double bx, double by, double size)
{
    return fabs(ax-bx) <= 1e-12*size && fabs(ay-by) <= 1e-12*size;
}

/* The four integrals of one pair. Returns 1 where no rule applies and 2 where the pair is attenuated away. */
static int integrate(const Job *j, const Medium *m, const Panel *e, const Panel *f, int equal, Pair *o)
{
    const int width = (int)j->width;
    int failed;
    memset(o, 0, sizeof *o);
    if (equal) {
        failed = itself(j, m, e, o);
    } else {
        const double dx = e->x+.5*e->ex-f->x-.5*f->ex, dy = e->y+.5*e->ey-f->y-.5*f->ey;
        double gap = sqrt(dx*dx+dy*dy)-.5*(e->length+f->length);      /* a lower bound */
        const double longest = fmax(e->length, f->length);
        if (gap > m->cut) return 2;
        if (gap < 2*longest) {
            int touching = 0, es = 0, fs = 0;
            for (int a = 0; a < 2; a++) for (int b = 0; b < 2; b++)
                if (same(e->x+a*e->ex, e->y+a*e->ey, f->x+b*f->ex, f->y+b*f->ey, longest)) {touching++; es = a; fs = b;}
            if (touching > 1) return 1;
            if (touching) failed = wedge(j, m, e, f, es, fs, 0, 0, 1, o, 0) || wedge(j, m, e, f, es, fs, 1, 0, 1, o, 0);
            else if (separation(e, f, 0, 1, 0, 1) >= BESIDE*fmin(e->length, f->length)) failed = bisect(j, m, e, f, 0, 1, 0, 1, o, 0);
            else failed = longest*hypot(m->k_re, m->k_im) > LONGEST || apply_beside(j, m, e, f, o);
        } else {
            const int qe = order_for(j, m, e->length, gap), qf = order_for(j, m, f->length, gap);
            failed = qe >= REFUSED || qf >= REFUSED ? bisect(j, m, e, f, 0, 1, 0, 1, o, 0)
                                                  : (apply_tensor(j, m, e, f, qe, qf, 0, 1, 0, 1, o), 0);
        }
    }
    if (failed) return 1;
    /* W = k^2 nx.ny S - a' b' G; the sign of a slope follows the side that the normal points to. */
    const double dot = e->nx*f->nx+e->ny*f->ny, turn = (e->ex*e->ny-e->ey*e->nx)*(f->ex*f->ny-f->ey*f->nx) > 0 ? 1 : -1;
    const double kr = dot*(m->k_re*m->k_re-m->k_im*m->k_im), ki = dot*2*m->k_re*m->k_im;
    for (int a = 0; a < width; a++) for (int b = 0; b < width; b++) {
        const double re = o->s[a][b][0], im = o->s[a][b][1];
        o->w[a][b][0] = kr*re-ki*im-turn*o->w[a][b][0];
        o->w[a][b][1] = kr*im+ki*re-turn*o->w[a][b][1];
    }
    return 0;
}

/* The sums of one pair of clusters: S, K, T and W by basis function, rows x columns each. */
typedef struct {Z *part[4]; int64_t rows, columns;} Sums;

static inline void gather(const Job *j, const Pair *p, const int64_t *row, const int64_t *column, const Sums *o, int swapped)
{
    const int width = (int)j->width;
    /* Seen from the other element the two normal derivatives change places. */
    const double (*from[4])[WIDTH][2] = {p->s, swapped ? p->t : p->k, swapped ? p->k : p->t, p->w};
    for (int z = 0; z < 4; z++) for (int a = 0; a < width; a++) for (int b = 0; b < width; b++) {
        const int64_t r = swapped ? row[b] : row[a], c = swapped ? column[a] : column[b];
        if (r < 0 || c < 0) continue;
        Z *to = o->part[z]+r*o->columns+c;
        to->re += from[z][a][b][0]; to->im += from[z][a][b][1];
    }
}

/* target += test weight * source weight * sums, for one kind of rows and columns */
static void spread(const Item *test, int64_t tests, const Item *source, int64_t sources, const Z *sums, int64_t row_step,
                   int64_t column_step, Z *target, int64_t stride)
{
    for (int64_t i = 0; i < tests; i++) {
        const Z t = test[i].weight, *from = sums+test[i].function*row_step;
        Z *to = target+test[i].row*stride;
        for (int64_t k = 0; k < sources; k++) {
            const Z c = source[k].weight, v = from[source[k].function*column_step];
            const double re = t.re*c.re-t.im*c.im, im = t.re*c.im+t.im*c.re;
            Z *z = to+source[k].row;
            z->re += re*v.re-im*v.im; z->im += re*v.im+im*v.re;
        }
    }
}

static Panel panel(const Job *j, int64_t e)
{
    const double *a = j->p0+2*e, *b = j->p1+2*e, *n = j->normal+2*e;
    const Panel p = {a[0], a[1], b[0]-a[0], b[1]-a[1], n[0], n[1], j->length[e]};
    return p;
}

/* Returns 0, 1 when some pair has no applicable rule (the caller then uses GHOST's own coefficients) or 2 without memory. */
EXPORT int ghost_fmm_nearfield(const Job *j, int64_t *next)
{
    int64_t i, size = 0;
    int status = 0;
    Z *space = 0;
    Pair p;
    const int64_t width = j->width;
    while (!status && (i = __atomic_fetch_add(next, 1, __ATOMIC_RELAXED)) < j->tasks) {
        const int64_t rows = j->task[2*i], columns = j->task[2*i+1];
        for (int64_t m = 0; m < j->media && !status; m++) {
            const Reach *r = j->reach+m;
            Sums o = {{0}, r->functions[rows], r->functions[columns]};
            const int64_t block = o.rows*o.columns;
            if (!block) continue;
            if (4*block > size) {
                free(space);
                size = 4*block; space = (Z*)malloc(sizeof(Z)*size);
                if (!space) {status = 2; break;}
            }
            memset(space, 0, sizeof(Z)*4*block);
            for (int z = 0; z < 4; z++) o.part[z] = space+z*block;
            for (int64_t s = r->start[rows]; s < r->start[rows+1] && !status; s++) {
                const Panel e = panel(j, r->element[s]);
                for (int64_t t = rows == columns ? s : r->start[columns]; t < r->start[columns+1]; t++) {
                    const Panel f = panel(j, r->element[t]);
                    const int swapped = (int)j->swapped, found = integrate(
                        j, j->medium+m, swapped ? &f : &e, swapped ? &e : &f, r->element[s] == r->element[t], &p);
                    if (found == 1) {status = 1; break;}
                    if (found) continue;
                    gather(j, &p, r->function+s*width, r->function+t*width, &o, swapped);
                    if (rows == columns && s != t) gather(j, &p, r->function+t*width, r->function+s*width, &o, !swapped);
                }
            }
            for (int64_t q = 0; q < j->polarizations && !status; q++) for (int side = 0; side < (rows == columns ? 1 : 2); side++) {
                Z *target = (Z*)j->target[4*i+2*q+side];
                if (!target) continue;
                const int64_t a = side ? columns : rows, b = side ? rows : columns;      /* tested and radiating cluster */
                for (int u = 0; u < 2; u++) for (int c = 0; c < 2; c++) {                /* trace or flux, charge or dipole */
                    const int64_t *it = r->items[4*q+u], *is = r->items[4*q+2+c];
                    const Z *from = o.part[u == c ? 3*u : (u != 0) == !side ? 2 : 1];
                    spread(r->item[4*q+u]+it[a], it[a+1]-it[a], r->item[4*q+2+c]+is[b], is[b+1]-is[b], from,
                           side ? 1 : o.columns, side ? o.columns : 1, target, j->stride[4*i+2*q+side]);
                }
            }
        }
    }
    if (status) __atomic_store_n(next, j->tasks, __ATOMIC_RELAXED);
    free(space);
    return status;
}

/* Which moments to form. Every task is one leaf in one medium. */
typedef struct {
    int64_t tasks, stride;                   /* stride: row length of the tables of rules */
    const double *nodes, *weights;           /* Gauss rules on [0, 1] */
    const int64_t *task;                     /* task x (cluster, medium, points per element, columns) */
    const int64_t *order;                    /* task x (test, source): highest mode, or -1 */
    const double *center;                    /* task x 2 */
    const double *const *scale;              /* task x (test, source): divisor of every mode */
    void *const *target;                     /* task x polarization x (test, source): modes x columns */
} Moments;

/* J_0..J_top at eight arguments with Im z <= 0, by downward recurrence. */
static void bessel(int top, const V8 zr, const V8 zi, double largest, V8 *re, V8 *im)
{
    const int start = (int)ceil(fmax(top, largest)+8*cbrt(largest)+12);
    const V8 size = zr*zr+zi*zi, wr = 2*zr/size, wi = -2*zi/size;          /* 2/z */
    V8 ar = all(0), ai = all(0), br = all(1e-80), bi = all(0), sr = all(0), si = all(0);
    for (int m = start; m >= 0; m--) {
        if (m <= top) {re[m] = br; im[m] = bi;}
        const double two = m ? 2 : 1;                                      /* exp(iz) = J_0 + 2 sum i^m J_m */
        switch (m & 3) {
            case 0: sr += two*br; si += two*bi; break;
            case 1: sr -= two*bi; si += two*br; break;
            case 2: sr -= two*br; si -= two*bi; break;
            default: sr += two*bi; si -= two*br;
        }
        if (!m) break;
        const V8 cr = m*(wr*br-wi*bi)-ar, ci = m*(wr*bi+wi*br)-ai;
        ar = br; ai = bi; br = cr; bi = ci;
        int large = 0;
        for (int h = 0; h < LANES; h++) large |= fabs(br[h])+fabs(bi[h]) > 1e100;
        if (large) {
            V8 f;
            for (int h = 0; h < LANES; h++) f[h] = fabs(br[h])+fabs(bi[h]) > 1e100 ? 1e-140 : 1;
            ar *= f; ai *= f; br *= f; bi *= f; sr *= f; si *= f;
            for (int n = m; n <= top; n++) {re[n] *= f; im[n] *= f;}
        }
    }
    V8 er, ei;
    for (int h = 0; h < LANES; h++) {const double g = exp(-zi[h]); er[h] = g*cos(zr[h]); ei[h] = g*sin(zr[h]);}
    const V8 norm = sr*sr+si*si, fr = (er*sr+ei*si)/norm, fi = (ei*sr-er*si)/norm;
    for (int m = 0; m <= top; m++) {const V8 a = re[m]*fr-im[m]*fi; im[m] = re[m]*fi+im[m]*fr; re[m] = a;}
}

static inline double total(const V8 a) {return ((a[0]+a[1])+(a[2]+a[3]))+((a[4]+a[5])+(a[6]+a[7]));}

/* a J_m exp(i m theta) over one element: moment[b*(2 top+1)+top+m] for m = -top..top */
static void element_moments(const Job *j, const Moments *o, const Medium *m, const Panel *e, const double *center,
                            int points, int top, V8 *re, V8 *im, Z *moment)
{
    const int width = (int)j->width, count = 2*top+1;
    memset(moment, 0, sizeof(Z)*width*count);
    for (int start = 0; start < points; start += LANES) {
        const double *x = o->nodes+points*o->stride+start, *w = o->weights+points*o->stride+start;
        V8 zr, zi, cr, ci, weight[WIDTH];
        double largest = 0;
        for (int h = 0; h < LANES; h++) {
            const int used = start+h < points;
            const double s = used ? x[h] : x[0], dx = e->x+s*e->ex-center[0], dy = e->y+s*e->ey-center[1];
            double r = hypot(dx, dy), value[WIDTH];
            basis(j->polynomial, width, s, value);
            for (int b = 0; b < width; b++) weight[b][h] = used ? w[h]*e->length*value[b] : 0;
            if (r > 0) {cr[h] = dx/r; ci[h] = dy/r;} else {cr[h] = 1; ci[h] = 0;}
            r = fmax(r, 1e-25/hypot(m->k_re, m->k_im));
            zr[h] = m->k_re*r; zi[h] = m->k_im*r;
            largest = fmax(largest, hypot(zr[h], zi[h]));
        }
        bessel(top, zr, zi, largest, re, im);
        V8 pr = all(1), pi = all(0);
        double sign = 1;
        for (int n = 0; n <= top; n++) {
            /* J exp(i n theta), and (-1)^n J exp(-i n theta) for order -n */
            const V8 a = re[n]*pr, b = im[n]*pi, c = re[n]*pi, d = im[n]*pr;
            const V8 ur = a-b, ui = c+d, vr = (a+b)*sign, vi = (d-c)*sign;
            for (int f = 0; f < width; f++) {
                Z *up = moment+f*count+top+n, *down = moment+f*count+top-n;
                up->re += total(ur*weight[f]); up->im += total(ui*weight[f]);
                if (n) {down->re += total(vr*weight[f]); down->im += total(vi*weight[f]);}
            }
            const V8 qr = pr*cr-pi*ci; pi = pr*ci+pi*cr; pr = qr;
            sign = -sign;
        }
    }
}

/* Returns 0, or 2 without memory. */
EXPORT int ghost_fmm_expansions(const Job *j, const Moments *o, int64_t *next)
{
    int64_t i;
    const int width = (int)j->width;
    while ((i = __atomic_fetch_add(next, 1, __ATOMIC_RELAXED)) < o->tasks) {
        const int64_t cluster = o->task[4*i], columns = o->task[4*i+3];
        const int points = (int)o->task[4*i+2], top = (int)(o->order[2*i] > o->order[2*i+1] ? o->order[2*i] : o->order[2*i+1]);
        const Medium *m = j->medium+o->task[4*i+1];
        const Reach *r = j->reach+o->task[4*i+1];
        const int64_t functions = r->functions[cluster], modes = 2*top+1, wide = modes+2;
        void *space = malloc(64+sizeof(V8)*2*(top+2)+sizeof(Z)*(width*wide+2*functions*modes));
        if (!space) {
            __atomic_store_n(next, o->tasks, __ATOMIC_RELAXED);
            return 2;
        }
        V8 *re = (V8*)(((uintptr_t)space+63) & ~(uintptr_t)63), *im = re+top+2;
        Z *moment = (Z*)(im+top+2), *sums = moment+width*wide;              /* function x (value, slope) x mode */
        memset(sums, 0, sizeof(Z)*2*functions*modes);
        for (int64_t s = r->start[cluster]; s < r->start[cluster+1]; s++) {
            const Panel e = panel(j, r->element[s]);
            element_moments(j, o, m, &e, o->center+2*i, points, top+1, re, im, moment);
            /* d/dn = k/2 ((nx + i ny) f_{m-1} + (-nx + i ny) f_{m+1}) */
            const Z a = {.5*(m->k_re*e.nx-m->k_im*e.ny), .5*(m->k_re*e.ny+m->k_im*e.nx)};
            const Z b = {.5*(-m->k_re*e.nx-m->k_im*e.ny), .5*(m->k_re*e.ny-m->k_im*e.nx)};
            for (int f = 0; f < width; f++) {
                const int64_t at = r->function[s*width+f];
                if (at < 0) continue;
                const Z *v = moment+f*wide+1;
                Z *value = sums+2*at*modes, *slope = value+modes;
                for (int64_t n = 0; n < modes; n++) {
                    value[n].re += v[n].re; value[n].im += v[n].im;
                    slope[n].re += a.re*v[n-1].re-a.im*v[n-1].im+b.re*v[n+1].re-b.im*v[n+1].im;
                    slope[n].im += a.re*v[n-1].im+a.im*v[n-1].re+b.re*v[n+1].im+b.im*v[n+1].re;
                }
            }
        }
        for (int64_t q = 0; q < j->polarizations; q++) for (int side = 0; side < 2; side++) {
            Z *target = (Z*)o->target[4*i+2*q+side];
            const int64_t p = o->order[2*i+side];
            const double *scale = o->scale[2*i+side];
            if (!target) continue;
            for (int kind = 0; kind < 2; kind++) {              /* trace and flux, or charge and dipole */
                const int64_t *first = r->items[4*q+2*side+kind]+cluster;
                for (int64_t t = first[0]; t < first[1]; t++) {
                    const Item item = r->item[4*q+2*side+kind][t];
                    const Z *from = sums+(2*item.function+kind)*modes+top;
                    for (int64_t n = -p; n <= p; n++) {
                        const Z v = from[side ? -n : n];
                        const double f = (side && (n & 1) ? -1 : 1)/scale[n+p];
                        Z *to = target+(n+p)*columns+item.row;
                        to->re += f*(item.weight.re*v.re-item.weight.im*v.im);
                        to->im += f*(item.weight.re*v.im+item.weight.im*v.re);
                    }
                }
            }
        }
        free(space);
    }
    return 0;
}
