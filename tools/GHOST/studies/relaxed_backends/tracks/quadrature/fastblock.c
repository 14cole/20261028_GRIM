/* One coefficient query of the P1 engine: classification, far pairs, near pair lists,
   Maue W and node scatter, for a list of observation and source elements.
   Planes are (4, mb, nb) complex, first index 2*a + b (a: observation hat, b: source hat);
   K = normal derivative at the observation point, D = at the source point. */
#include "fastfar.c"

typedef struct { const double *p0, *seg, *nrm, *len; const int64_t *ids; } geom;
enum { FAR = 0, SELF = 1, TOUCH = 2 /* +2*obs_end + src_end */, FIXED = 6, ADAPT = 7, SKIP = 8 };

static inline double pd2(const double *x, const double *a, const double *e, double *t) {
    double dx = x[0]-a[0], dy = x[1]-a[1], l = e[0]*e[0]+e[1]*e[1];
    *t = l > 0 ? (dx*e[0]+dy*e[1])/l : 0;
    double c = *t < 0 ? 0 : *t > 1 ? 1 : *t;
    dx -= c*e[0]; dy -= c*e[1];
    return dx*dx+dy*dy;
}
/* assembly.separation.requires_adaptive (thresholds .75, .25, .5 of the longer panel) */
static int adaptive(const geom *g, int64_t i, int64_t j, double dist, double scale) {
    if (dist < .75*scale) return 1;
    double half = .5*(g->len[i]+g->len[j]);
    if (dist >= half+.5*scale) return 0;
    const double *a = g->p0+2*i, *u = g->seg+2*i, *b = g->p0+2*j, *v = g->seg+2*j;
    double a1[2] = {a[0]+u[0], a[1]+u[1]}, b1[2] = {b[0]+v[0], b[1]+v[1]}, t[4], d[4];
    d[0] = pd2(a, b, v, t); d[1] = pd2(a1, b, v, t+1); d[2] = pd2(b, a, u, t+2); d[3] = pd2(b1, a, u, t+3);
    double cr = u[0]*v[1]-u[1]*v[0];
    if (cr != 0) {
        double wx = b[0]-a[0], wy = b[1]-a[1], s = (wx*v[1]-wy*v[0])/cr, r = (wx*u[1]-wy*u[0])/cr;
        if (s >= 0 && s <= 1 && r >= 0 && r <= 1) return 1;
    }
    for (int k = 0; k < 4; ++k) {
        if (d[k] < .0625*scale*scale) return 1;
        if (t[k] > 0 && t[k] < 1 && d[k] < .25*scale*scale) return 1;
    }
    return 0;
}
/* touching code or -1; acute pairs (Bernstein radius below 2) are left to the package */
static int touching(const geom *g, int64_t i, int64_t j, double tol) {
    for (int a = 0; a < 2; ++a) for (int b = 0; b < 2; ++b) {
        double x = g->p0[2*i]+a*g->seg[2*i]-g->p0[2*j]-b*g->seg[2*j], y = g->p0[2*i+1]+a*g->seg[2*i+1]-g->p0[2*j+1]-b*g->seg[2*j+1];
        double d = sqrt(x*x+y*y);
        if (d <= tol || (g->ids[2*i+a] == g->ids[2*j+b] && d <= 2*tol)) {
            double s = a ? -1. : 1., r = b ? -1. : 1.;
            double u0 = s*g->seg[2*i], u1 = s*g->seg[2*i+1], v0 = r*g->seg[2*j], v1 = r*g->seg[2*j+1];
            double dot = u0*v0+u1*v1, cross = fabs(u0*v1-u1*v0);
            for (int k = 0; k < 2; ++k) {
                double n = k ? u0*u0+u1*u1 : v0*v0+v1*v1, zr = 2*dot/n-1, zi = 2*cross/n;
                /* |z-1| + |z+1| = rho + 1/rho; rho >= 2 iff the sum >= 2.5 */
                if (hypot(zr-1, zi)+hypot(zr+1, zi) < 2.5) return ADAPT;
            }
            return TOUCH+2*a+b;
        }
    }
    return -1;
}

/* Far part and codes. Returns the number of nonfar pairs (excluding SKIP), or -1. */
int64_t block_far(const model *m, const geom *g, int64_t mb, const int64_t *er, int64_t nb, const int64_t *ec,
                  double far_ratio, double cut, int q, const double *t, const double *qw, uint8_t *codes,
                  double *restrict S, double *restrict K, double *restrict D) {
    int64_t np = nb*q, plane = mb*nb, near = 0;
    double *mem = aligned_alloc(64, ((size_t)(np*18 + nb*48 + 256)*8 + 63)/64*64);
    if (!mem) return -1;
    double *sx = mem, *sy = sx+np, *dx = sy+np, *dy = dx+np, *s = dy+np, *gr = s+np, *gi = gr+np, *er_ = gi+np, *ei = er_+np;
    double *scratch = ei+np, *part = scratch+4*np, *acc = part+12*nb, *mk = acc+24*nb;
    double *cx = mk+nb, *cy = cx+nb, *cl = cy+nb, *nx = cl+nb, *ny = nx+nb, *r2 = ny+nb;
    for (int64_t j = 0; j < nb; ++j) {
        int64_t e = ec[j];
        for (int l = 0; l < q; ++l) { sx[l*nb+j] = g->p0[2*e]+t[l]*g->seg[2*e]; sy[l*nb+j] = g->p0[2*e+1]+t[l]*g->seg[2*e+1]; }
        cx[j] = g->p0[2*e]+.5*g->seg[2*e]; cy[j] = g->p0[2*e+1]+.5*g->seg[2*e+1]; cl[j] = g->len[e];
        nx[j] = g->nrm[2*e]; ny[j] = g->nrm[2*e+1];
    }
    const double rate = -m->ki;
    for (int64_t i = 0; i < mb; ++i) {
        const int64_t e = er[i];
        const double li = g->len[e], mx = g->p0[2*e]+.5*g->seg[2*e], my = g->p0[2*e+1]+.5*g->seg[2*e+1];
        uint8_t *code = codes+i*nb;
        int64_t any = 0;
        #pragma GCC ivdep
        for (int64_t j = 0; j < nb; ++j) {
            double a = mx-cx[j], b = my-cy[j], d2 = a*a+b*b, sc = li > cl[j] ? li : cl[j];
            r2[j] = d2;
            double lower = sqrt(d2)-.5*(li+cl[j]);
            int near_ = d2 < far_ratio*far_ratio*sc*sc, skip = rate*lower >= cut;
            mk[j] = near_ || skip ? 0. : li*cl[j];
            code[j] = near_ ? FIXED : skip ? SKIP : FAR;
        }
        for (int64_t j = 0; j < nb; ++j) {
            any += code[j] == FAR;
            const int64_t f = ec[j];
            if (code[j] != FIXED) {
                /* a long thin mesh can join far elements only through identical nodes: never with ratio >= 3 */
                continue;
            }
            ++near;
            if (e == f) { code[j] = SELF; continue; }
            int c = touching(g, e, f, 1e-9);
            if (c >= 0) { code[j] = c; continue; }
            double dist = sqrt(r2[j]), sc = li > cl[j] ? li : cl[j];
            if (adaptive(g, e, f, dist, sc)) code[j] = ADAPT;
        }
        if (!any) {
            for (int c = 0; c < 4; ++c) for (double *v = 0;;) { (void)v;
                memset(S+2*(c*plane+i*nb), 0, (size_t)nb*16); memset(K+2*(c*plane+i*nb), 0, (size_t)nb*16);
                memset(D+2*(c*plane+i*nb), 0, (size_t)nb*16); break; }
            continue;
        }
        memset(acc, 0, (size_t)nb*24*8);
        const double n0 = g->nrm[2*e], n1 = g->nrm[2*e+1];
        for (int k = 0; k < q; ++k) {
            const double ox = g->p0[2*e]+t[k]*g->seg[2*e], oy = g->p0[2*e+1]+t[k]*g->seg[2*e+1];
            #pragma GCC ivdep
            for (int64_t p = 0; p < np; ++p) {
                double a = ox-sx[p], b = oy-sy[p], v = a*a+b*b;
                dx[p] = a; dy[p] = b; s[p] = v > 1e-24 ? v : 1e-24;
            }
            fast_kernels(m, (int)np, s, gr, gi, er_, ei, scratch);
            memset(part, 0, (size_t)nb*12*8);
            for (int l = 0; l < q; ++l) {
                const double w0 = qw[l]*(1.-t[l]), w1 = qw[l]*t[l];
                const double *restrict X = dx+l*nb, *restrict Y = dy+l*nb, *restrict A = gr+l*nb, *restrict B = gi+l*nb,
                             *restrict C = er_+l*nb, *restrict E = ei+l*nb;
                double *restrict P = part;
                #pragma GCC ivdep
                for (int64_t j = 0; j < nb; ++j) {
                    double ij = -(X[j]*n0+Y[j]*n1), ji = X[j]*nx[j]+Y[j]*ny[j];
                    P[j] += w0*A[j]; P[nb+j] += w0*B[j]; P[2*nb+j] += w1*A[j]; P[3*nb+j] += w1*B[j];
                    P[4*nb+j] += w0*C[j]*ij; P[5*nb+j] += w0*E[j]*ij; P[6*nb+j] += w1*C[j]*ij; P[7*nb+j] += w1*E[j]*ij;
                    P[8*nb+j] += w0*C[j]*ji; P[9*nb+j] += w0*E[j]*ji; P[10*nb+j] += w1*C[j]*ji; P[11*nb+j] += w1*E[j]*ji;
                }
            }
            for (int a = 0; a < 2; ++a) {
                const double wo = qw[k]*(a ? t[k] : 1.-t[k]);
                double *restrict T = acc+12*nb*a;
                #pragma GCC ivdep
                for (int64_t p = 0; p < 12*nb; ++p) T[p] += wo*part[p];
            }
        }
        for (int a = 0; a < 2; ++a) for (int b = 0; b < 2; ++b) {
            const double *restrict T = acc+12*nb*a;
            double *out[3] = {S+2*((2*a+b)*plane+i*nb), K+2*((2*a+b)*plane+i*nb), D+2*((2*a+b)*plane+i*nb)};
            for (int c = 0; c < 3; ++c) {
                double *restrict o = out[c];
                const double *restrict re = T+(4*c+2*b)*nb, *restrict im = re+nb;
                #pragma GCC ivdep
                for (int64_t j = 0; j < nb; ++j) { o[2*j] = re[j]*mk[j]; o[2*j+1] = im[j]*mk[j]; }
            }
        }
    }
    free(mem);
    return near;
}

/* One quadrature rule (x, y, w; Q points in local coordinates) for np listed pairs, written into the planes.
   code >= TOUCH && code < FIXED: x and y are distances from the shared corner. */
int block_pairs(const model *m, const geom *g, int64_t np, const int64_t *I, const int64_t *J, const int64_t *er, const int64_t *ec,
                const uint8_t *codes, int64_t mb, int64_t nb, int Q, const double *x, const double *y, const double *w,
                double *restrict S, double *restrict K, double *restrict D) {
    enum { C = 32 };
    const int64_t plane = mb*nb;
    double *mem = aligned_alloc(64, ((size_t)Q*C*11*8+63)/64*64);
    if (!mem) return 1;
    double *dx = mem, *dy = dx+Q*C, *s = dy+Q*C, *gr = s+Q*C, *gi = gr+Q*C, *er_ = gi+Q*C, *ei = er_+Q*C, *scratch = ei+Q*C;
    for (int64_t o = 0; o < np; o += C) {
        const int c = np-o < C ? (int)(np-o) : C;
        double ox[C], oy[C], ax[C], ay[C], bx[C], by[C], n0[C], n1[C], m0[C], m1[C], L[C], T[24][C];
        for (int p = 0; p < c; ++p) {
            int64_t e = er[I[o+p]], f = ec[J[o+p]];
            int code = codes[I[o+p]*nb+J[o+p]], a = 0, b = 0, corner = code >= TOUCH && code < FIXED;
            if (corner) { a = (code-TOUCH)>>1; b = (code-TOUCH)&1; }
            ax[p] = (a ? -1 : 1)*g->seg[2*e]; ay[p] = (a ? -1 : 1)*g->seg[2*e+1];
            bx[p] = (b ? -1 : 1)*g->seg[2*f]; by[p] = (b ? -1 : 1)*g->seg[2*f+1];
            ox[p] = corner ? 0. : g->p0[2*e]-g->p0[2*f]; oy[p] = corner ? 0. : g->p0[2*e+1]-g->p0[2*f+1];
            n0[p] = g->nrm[2*e]; n1[p] = g->nrm[2*e+1]; m0[p] = g->nrm[2*f]; m1[p] = g->nrm[2*f+1];
            L[p] = g->len[e]*g->len[f];
        }
        for (int l = 0; l < Q; ++l) {
            #pragma GCC ivdep
            for (int p = 0; p < c; ++p) {
                double u = ox[p]+x[l]*ax[p]-y[l]*bx[p], v = oy[p]+x[l]*ay[p]-y[l]*by[p], r = u*u+v*v;
                dx[l*c+p] = u; dy[l*c+p] = v; s[l*c+p] = r > 1e-300 ? r : 1e-300;
            }
        }
        fast_kernels(m, Q*c, s, gr, gi, er_, ei, scratch);
        memset(T, 0, sizeof T);
        for (int l = 0; l < Q; ++l) {
            const double w00 = w[l]*(1-x[l])*(1-y[l]), w01 = w[l]*(1-x[l])*y[l], w10 = w[l]*x[l]*(1-y[l]), w11 = w[l]*x[l]*y[l];
            #pragma GCC ivdep
            for (int p = 0; p < c; ++p) {
                double A = gr[l*c+p], B = gi[l*c+p], E = er_[l*c+p], F = ei[l*c+p];
                double ij = -(dx[l*c+p]*n0[p]+dy[l*c+p]*n1[p]), ji = dx[l*c+p]*m0[p]+dy[l*c+p]*m1[p];
                double ke = E*ij, kf = F*ij, de = E*ji, df = F*ji;
                T[0][p] += w00*A; T[1][p] += w00*B; T[2][p] += w01*A; T[3][p] += w01*B;
                T[4][p] += w10*A; T[5][p] += w10*B; T[6][p] += w11*A; T[7][p] += w11*B;
                T[8][p] += w00*ke; T[9][p] += w00*kf; T[10][p] += w01*ke; T[11][p] += w01*kf;
                T[12][p] += w10*ke; T[13][p] += w10*kf; T[14][p] += w11*ke; T[15][p] += w11*kf;
                T[16][p] += w00*de; T[17][p] += w00*df; T[18][p] += w01*de; T[19][p] += w01*df;
                T[20][p] += w10*de; T[21][p] += w10*df; T[22][p] += w11*de; T[23][p] += w11*df;
            }
        }
        for (int p = 0; p < c; ++p) {
            int64_t at = I[o+p]*nb+J[o+p];
            int code = codes[at], flip = code >= TOUCH && code < FIXED ? code-TOUCH : 0;
            for (int h = 0; h < 4; ++h) {
                int from = h^flip;             /* local hat 0 is at the shared corner */
                double *o3[3] = {S, K, D};
                for (int v = 0; v < 3; ++v) {
                    o3[v][2*(h*plane+at)] = T[8*v+2*from][p]*L[p]; o3[v][2*(h*plane+at)+1] = T[8*v+2*from+1][p]*L[p];
                }
            }
        }
    }
    free(mem);
    return 0;
}

/* W = -k^2 (n.n') S + tangential part, over every pair of the block. */
void block_maue(const geom *g, double kr, double ki, int64_t mb, const int64_t *er, int64_t nb, const int64_t *ec,
                const double *restrict S, double *restrict W) {
    const int64_t P = 2*mb*nb;
    const double a = kr*kr-ki*ki, b = 2*kr*ki;
    for (int64_t i = 0; i < mb; ++i) {
        const double n0 = g->nrm[2*er[i]], n1 = g->nrm[2*er[i]+1], li = g->len[er[i]];
        const double *restrict s = S+2*i*nb; double *restrict w = W+2*i*nb;
        for (int64_t j = 0; j < nb; ++j) {
            int64_t f = ec[j];
            double c = -(n0*g->nrm[2*f]+n1*g->nrm[2*f+1]), l = 1./(li*g->len[f]);
            double re = (s[2*j]+s[P+2*j]+s[2*P+2*j]+s[3*P+2*j])*l, im = (s[2*j+1]+s[P+2*j+1]+s[2*P+2*j+1]+s[3*P+2*j+1])*l;
            for (int h = 0; h < 4; ++h) {
                double x = s[h*P+2*j], y = s[h*P+2*j+1], sg = h == 0 || h == 3 ? 1. : -1.;
                w[h*P+2*j] = c*(a*x-b*y)+sg*re; w[h*P+2*j+1] = c*(a*y+b*x)+sg*im;
            }
        }
    }
}

/* matrix[row_map[node(i,a)], col_map[node(j,b)]] += weight[node(i,a)]*coef[i]*V[2a+b, i, j] over masked columns. */
int block_scatter(const geom *g, int64_t mb, const int64_t *er, int64_t nb, const int64_t *ec, const double *V,
                  const int64_t *row_map, const int64_t *col_map, const double *weight, const double *coef,
                  const uint8_t *col_mask, double *M, int64_t rs, int64_t cs) {
    int64_t *at = malloc((size_t)nb*32+64);
    if (!at) return 1;
    int64_t *js = at+2*nb, n[2] = {0, 0};
    for (int b = 0; b < 2; ++b) for (int64_t j = 0; j < nb; ++j) {
        int64_t c = col_mask[ec[j]] ? col_map[g->ids[2*ec[j]+b]] : -1;
        if (c >= 0) { at[b*nb+n[b]] = 2*c*cs; js[b*nb+n[b]++] = 2*j; }
    }
    for (int64_t i = 0; i < mb; ++i) for (int a = 0; a < 2; ++a) {
        int64_t node = g->ids[2*er[i]+a], r = row_map[node];
        if (r < 0) continue;
        double fr = 1., fi = 0.;
        if (weight) { fr = weight[2*node]; fi = weight[2*node+1]; }
        if (coef) { double x = coef[2*er[i]], y = coef[2*er[i]+1], z = fr*x-fi*y; fi = fr*y+fi*x; fr = z; }
        double *row = M+2*r*rs;
        for (int b = 0; b < 2; ++b) {
            const double *v = V+2*((2*a+b)*mb*nb+i*nb);
            const int64_t *c = at+b*nb, *jj = js+b*nb;
            for (int64_t p = 0; p < n[b]; ++p) {
                double x = v[jj[p]], y = v[jj[p]+1];
                row[c[p]] += fr*x-fi*y; row[c[p]+1] += fr*y+fi*x;
            }
        }
    }
    free(at);
    return 0;
}
