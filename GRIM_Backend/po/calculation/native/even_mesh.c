/* Even triangles for the full-wave solver, on the skin that the triangles of a CAD mesh draw.
 *
 * Long sides are split, short ones closed up, sides turned to the better diagonal and corners moved to
 * the middle of what surrounds them, some rounds of each. Sharp edges stay, and so do the borders between
 * parts of the skin with different numbers. No step leaves the given skin by more than ``allow``.
 * The skin has to be closed, with every side in two triangles that run along it in opposite ways.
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

#define LONG 1.3333         /* a side is split beyond this and closed up below SHORT, per wanted side */
#define SHORT 0.7
#define LEAF 4

typedef struct {double low[3], high[3]; int left, right, first, count;} Box;
/* Triangles, or lines, whose third corner is their second, sorted into boxes. */
typedef struct {double (*corner)[3][3], (*along)[3]; int *order; Box *box; int boxes, count;} Tree;

typedef struct {
    double (*p)[3]; int points, point_room;
    int (*f)[3], *part; unsigned char (*edge)[3]; int faces, face_room;     /* f[i][0] < 0: gone */
    int **of, *ofs, *of_room;                       /* the triangles of each point */
    Tree skin, lines;
    double want, allow, sharp;
    volatile const int *stop;
    int failed;
} Mesh;

static double dot(const double *a, const double *b) {return a[0]*b[0] + a[1]*b[1] + a[2]*b[2];}
static void less(const double *a, const double *b, double *c) {for (int i = 0; i < 3; i++) c[i] = a[i] - b[i];}
static void cross(const double *a, const double *b, double *c)
{
    c[0] = a[1]*b[2] - a[2]*b[1]; c[1] = a[2]*b[0] - a[0]*b[2]; c[2] = a[0]*b[1] - a[1]*b[0];
}
static double apart2(const double *a, const double *b) {double d[3]; less(a, b, d); return dot(d, d);}
static double unit(double *a) {double n = sqrt(dot(a, a)); if (n > 0) for (int i = 0; i < 3; i++) a[i] /= n; return n;}
static double normal(const double *a, const double *b, const double *c, double *n)     /* returns twice the area */
{
    double u[3], v[3]; less(b, a, u); less(c, a, v); cross(u, v, n); return unit(n);
}
/* 1 for three equal sides, 0 for a triangle without area. */
static double shape(const double *a, const double *b, const double *c)
{
    double n[3], twice = normal(a, b, c, n), sum = apart2(a, b) + apart2(b, c) + apart2(c, a);
    return sum > 0 ? 2.0*sqrt(3.0)*twice/sum : 0.0;
}

/* The point of a triangle, or line, nearest to p. */
static void closest(const double t[3][3], const double *p, double *out)
{
    const double *a = t[0], *b = t[1], *c = t[2]; double ab[3], ac[3], ap[3], bp[3], cp[3];
    less(b, a, ab); less(c, a, ac); less(p, a, ap);
    double d1 = dot(ab, ap), d2 = dot(ac, ap), v = 0, w = 0;
    if (!memcmp(b, c, 3*sizeof *b)) {
        double l = dot(ab, ab); v = l > 0 ? d1/l : 0; v = v < 0 ? 0 : v > 1 ? 1 : v;
    } else if (!(d1 <= 0 && d2 <= 0)) {
        less(p, b, bp); less(p, c, cp);
        double d3 = dot(ab, bp), d4 = dot(ac, bp), d5 = dot(ab, cp), d6 = dot(ac, cp);
        double vc = d1*d4 - d3*d2, vb = d5*d2 - d1*d6, va = d3*d6 - d5*d4;
        if (d3 >= 0 && d4 <= d3) v = 1;
        else if (vc <= 0 && d1 >= 0 && d3 <= 0) v = d1/(d1 - d3);
        else if (d6 >= 0 && d5 <= d6) w = 1;
        else if (vb <= 0 && d2 >= 0 && d6 <= 0) w = d2/(d2 - d6);
        else if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) {w = (d4 - d3)/((d4 - d3) + (d5 - d6)); v = 1 - w;}
        else {double s = 1.0/(va + vb + vc); v = vb*s; w = vc*s;}
    }
    for (int i = 0; i < 3; i++) out[i] = a[i] + v*ab[i] + w*ac[i];
}

static void sort_box(Tree *t, const double (*middle)[3], int me)
{
    Box *b = t->box + me;
    for (int c = 0; c < 3; c++) {b->low[c] = INFINITY; b->high[c] = -INFINITY;}
    double low[3] = {INFINITY, INFINITY, INFINITY}, high[3] = {-INFINITY, -INFINITY, -INFINITY};
    for (int i = b->first; i < b->first + b->count; i++) for (int c = 0; c < 3; c++) {
        int at = t->order[i];
        for (int k = 0; k < 3; k++) {
            double x = t->corner[at][k][c]; if (x < b->low[c]) b->low[c] = x; if (x > b->high[c]) b->high[c] = x;
        }
        if (middle[at][c] < low[c]) low[c] = middle[at][c];
        if (middle[at][c] > high[c]) high[c] = middle[at][c];
    }
    b->left = b->right = -1;
    if (b->count <= LEAF) return;
    int axis = 0;
    for (int c = 1; c < 3; c++) if (high[c] - low[c] > high[axis] - low[axis]) axis = c;
    int from = b->first, to = b->first + b->count - 1, half = b->first + b->count/2;
    while (from < to) {         /* puts the middle one in its place, with smaller ones before it */
        double pivot = middle[t->order[(from + to)/2]][axis]; int i = from, j = to;
        while (i <= j) {
            while (middle[t->order[i]][axis] < pivot) i++;
            while (middle[t->order[j]][axis] > pivot) j--;
            if (i <= j) {int s = t->order[i]; t->order[i] = t->order[j]; t->order[j] = s; i++; j--;}
        }
        if (half <= j) to = j; else if (half >= i) from = i; else break;
    }
    int first = b->first, count = b->count, left = t->boxes, right = t->boxes + 1;
    t->boxes += 2; b->left = left; b->right = right;
    t->box[left].first = first; t->box[left].count = half - first;
    t->box[right].first = half; t->box[right].count = first + count - half;
    sort_box(t, middle, left); sort_box(t, middle, right);
}

/* Takes over ``corner``. For triangles ``along`` is the normal, for lines the direction. */
static int plant(Tree *t, double (*corner)[3][3], int count, int lines)
{
    t->corner = corner; t->count = count; t->boxes = 1;
    double (*middle)[3] = malloc((size_t)(count + 1)*sizeof *middle);
    t->along = malloc((size_t)(count + 1)*sizeof *t->along); t->order = malloc((size_t)(count + 1)*sizeof *t->order);
    t->box = malloc((size_t)(2*count + 2)*sizeof *t->box);
    if (!middle || !t->along || !t->order || !t->box) {free(middle); return 0;}
    for (int i = 0; i < count; i++) {
        t->order[i] = i;
        for (int c = 0; c < 3; c++) middle[i][c] = (corner[i][0][c] + corner[i][1][c] + corner[i][2][c])/3.0;
        if (lines) {less(corner[i][1], corner[i][0], t->along[i]); unit(t->along[i]);}
        else normal(corner[i][0], corner[i][1], corner[i][2], t->along[i]);
    }
    t->box[0].first = 0; t->box[0].count = count;
    if (count) sort_box(t, (const double (*)[3])middle, 0);
    free(middle);
    return 1;
}

static double box_apart(const Box *b, const double *p)
{
    double sum = 0;
    for (int c = 0; c < 3; c++) {double d = p[c] < b->low[c] ? b->low[c] - p[c] : p[c] > b->high[c] ? p[c] - b->high[c] : 0; sum += d*d;}
    return sum;
}

/* The nearest place, of those that lie along ``way``, within ``reach``. Returns how far it is, squared. */
static double nearest(const Tree *t, const double *p, const double *way, int lines, double reach, double *out)
{
    double best = reach*reach; int stack[128], top = 0, found = 0;
    if (!t->count) return INFINITY;
    stack[top++] = 0;
    while (top) {
        const Box *b = t->box + stack[--top];
        if (box_apart(b, p) > best) continue;
        if (b->left >= 0) {
            double l = box_apart(t->box + b->left, p), r = box_apart(t->box + b->right, p);
            stack[top++] = l < r ? b->right : b->left; stack[top++] = l < r ? b->left : b->right;
            continue;
        }
        for (int i = b->first; i < b->first + b->count; i++) {
            int at = t->order[i]; double x[3], same = dot(t->along[at], way);
            if ((lines ? fabs(same) : same) < 0.35) continue;
            closest(t->corner[at], p, x);
            double d = apart2(x, p);
            if (d <= best) {best = d; found = 1; memcpy(out, x, sizeof x);}
        }
    }
    return found ? best : INFINITY;
}

static int join(Mesh *m, int v, int face)
{
    if (m->ofs[v] == m->of_room[v]) {
        int room = m->of_room[v] ? 2*m->of_room[v] : 8, *more = realloc(m->of[v], (size_t)room*sizeof *more);
        if (!more) {m->failed = 1; return 0;}
        m->of[v] = more; m->of_room[v] = room;
    }
    m->of[v][m->ofs[v]++] = face;
    return 1;
}
static void leave(Mesh *m, int v, int face)
{
    for (int i = 0; i < m->ofs[v]; i++) if (m->of[v][i] == face) {m->of[v][i] = m->of[v][--m->ofs[v]]; return;}
}
static int new_point(Mesh *m, const double *x)
{
    if (m->points == m->point_room) {
        size_t room = (size_t)(m->point_room*2 + 64);
        double (*p)[3] = realloc(m->p, room*sizeof *p); if (p) m->p = p;
        int **of = realloc(m->of, room*sizeof *of); if (of) m->of = of;
        int *ofs = realloc(m->ofs, room*sizeof *ofs); if (ofs) m->ofs = ofs;
        int *of_room = realloc(m->of_room, room*sizeof *of_room); if (of_room) m->of_room = of_room;
        if (!p || !of || !ofs || !of_room) {m->failed = 1; return -1;}
        m->point_room = (int)room;
    }
    int v = m->points++;
    memcpy(m->p[v], x, 3*sizeof *x); m->of[v] = NULL; m->ofs[v] = m->of_room[v] = 0;
    return v;
}
static int new_face(Mesh *m, int a, int b, int c, int part, int ab, int bc, int ca)
{
    if (m->faces == m->face_room) {
        size_t room = (size_t)(m->face_room*2 + 64);
        int (*f)[3] = realloc(m->f, room*sizeof *f); if (f) m->f = f;
        int *own = realloc(m->part, room*sizeof *own); if (own) m->part = own;
        unsigned char (*edge)[3] = realloc(m->edge, room*sizeof *edge); if (edge) m->edge = edge;
        if (!f || !own || !edge) {m->failed = 1; return -1;}
        m->face_room = (int)room;
    }
    int i = m->faces++;
    m->f[i][0] = a; m->f[i][1] = b; m->f[i][2] = c; m->part[i] = part;
    m->edge[i][0] = (unsigned char)ab; m->edge[i][1] = (unsigned char)bc; m->edge[i][2] = (unsigned char)ca;
    join(m, a, i); join(m, b, i); join(m, c, i);
    return i;
}

/* The triangle in which the side runs from a to b, and at which of its corners it begins; -1 for none. */
static int side_of(const Mesh *m, int a, int b, int *at)
{
    *at = 0;
    for (int i = 0; i < m->ofs[a]; i++) {
        int t = m->of[a][i];
        for (int k = 0; k < 3; k++) if (m->f[t][k] == a && m->f[t][(k + 1)%3] == b) {*at = k; return t;}
    }
    return -1;
}
/* Corners that both a and b have a side to. */
static int in_common(const Mesh *m, int a, int b)
{
    int count = 0;
    for (int i = 0; i < m->ofs[a]; i++) {       /* each neighbor of a follows it in one triangle */
        const int *f = m->f[m->of[a][i]]; int k = f[0] == a ? 0 : f[1] == a ? 1 : 2, x = f[(k + 1)%3], at;
        if (x != b && (side_of(m, b, x, &at) >= 0 || side_of(m, x, b, &at) >= 0)) count++;
    }
    return count;
}
/* 0 for a point on smooth skin, 1 on an edge that goes on, with the two next ones in ``next``, 2 for a corner. */
static int kind(const Mesh *m, int v, int *next)
{
    int count = 0, two[2] = {-1, -1};
    for (int i = 0; i < m->ofs[v]; i++) {
        int t = m->of[v][i]; const int *f = m->f[t]; int k = f[0] == v ? 0 : f[1] == v ? 1 : 2;
        if (m->edge[t][k]) {if (count < 2) two[count] = f[(k + 1)%3]; count++;}
    }
    if (next) {next[0] = two[0]; next[1] = two[1];}
    if (!count) return 0;
    if (count != 2) return 2;
    double a[3], b[3]; less(m->p[v], m->p[two[0]], a); less(m->p[two[1]], m->p[v], b); unit(a); unit(b);
    return dot(a, b) > 0.8 ? 1 : 2;
}
static double *middle_of(const Mesh *m, int v, double *n)      /* the normal of the skin at a point */
{
    n[0] = n[1] = n[2] = 0;
    for (int i = 0; i < m->ofs[v]; i++) {
        const int *f = m->f[m->of[v][i]]; double x[3], twice = normal(m->p[f[0]], m->p[f[1]], m->p[f[2]], x);
        for (int c = 0; c < 3; c++) n[c] += twice*x[c];
    }
    unit(n); return n;
}

/* Whether a triangle in place of another lies on the given skin and faces the same way. */
static int fits(const Mesh *m, const double *a, const double *b, const double *c, const double *before, double turn)
{
    double n[3], x[3], mid[3];
    if (normal(a, b, c, n) <= 0) return 0;
    double same = dot(n, before);
    if (same > 1 - 1e-9) return 1;
    if (same < turn) return 0;
    for (int k = 0; k < 3; k++) mid[k] = (a[k] + b[k] + c[k])/3.0;
    return nearest(&m->skin, mid, n, 0, m->allow, x) < INFINITY;
}

static void split(Mesh *m, int a, int b)
{
    int k, j, t = side_of(m, a, b, &k), s = side_of(m, b, a, &j);
    if (t < 0 || s < 0) return;
    int c = m->f[t][(k + 2)%3], d = m->f[s][(j + 2)%3], e = m->edge[t][k]; double x[3], y[3], n[3], o[3];
    for (int i = 0; i < 3; i++) x[i] = 0.5*(m->p[a][i] + m->p[b][i]);
    if (e) {less(m->p[b], m->p[a], n); unit(n); if (nearest(&m->lines, x, n, 1, m->allow, y) < INFINITY) memcpy(x, y, sizeof x);}
    else {
        normal(m->p[a], m->p[b], m->p[c], n); normal(m->p[b], m->p[a], m->p[d], o);
        for (int i = 0; i < 3; i++) n[i] += o[i];
        unit(n); if (nearest(&m->skin, x, n, 0, m->allow, y) < INFINITY) memcpy(x, y, sizeof x);
    }
    int v = new_point(m, x); if (v < 0) return;
    int bc = m->edge[t][(k + 1)%3], ca = m->edge[t][(k + 2)%3], ad = m->edge[s][(j + 1)%3], db = m->edge[s][(j + 2)%3];
    /* t becomes (a, v, c) and s (v, a, d) */
    leave(m, b, t); leave(m, b, s);
    m->f[t][k] = a; m->f[t][(k + 1)%3] = v; m->edge[t][(k + 1)%3] = 0; (void)ca;
    m->f[s][j] = v; m->edge[s][(j + 2)%3] = 0; (void)ad;
    join(m, v, t); join(m, v, s);
    new_face(m, v, b, c, m->part[t], e, bc, 0); new_face(m, b, v, d, m->part[s], e, 0, db);
}

/* Move ``gone`` onto ``kept``, which it has a side to, and take out the two triangles between them. */
static void merge(Mesh *m, int gone, int kept)
{
    int k, j, t = side_of(m, gone, kept, &k), s = side_of(m, kept, gone, &j);
    /* sides that become one keep the mark of an edge */
    int c = m->f[t][(k + 2)%3], d = m->f[s][(j + 2)%3], at;
    int mark_c = m->edge[t][(k + 1)%3] | m->edge[t][(k + 2)%3], mark_d = m->edge[s][(j + 1)%3] | m->edge[s][(j + 2)%3];
    for (int i = 0; i < 3; i++) {leave(m, m->f[t][i], t); leave(m, m->f[s][i], s);}
    m->f[t][0] = m->f[s][0] = -1;
    while (m->ofs[gone]) {
        int u = m->of[gone][--m->ofs[gone]];
        for (int i = 0; i < 3; i++) if (m->f[u][i] == gone) m->f[u][i] = kept;
        join(m, kept, u);
    }
    for (int side = 0; side < 2; side++) {
        int other = side ? d : c, mark = side ? mark_d : mark_c, u;
        if ((u = side_of(m, kept, other, &at)) >= 0) m->edge[u][at] = (unsigned char)mark;
        if ((u = side_of(m, other, kept, &at)) >= 0) m->edge[u][at] = (unsigned char)mark;
    }
}

/* Close up a short side, if the skin stays where it is. */
static int close_up(Mesh *m, int gone, int kept)
{
    int next[2], k, j, what = kind(m, gone, next);
    if (what == 2) return 0;
    int t = side_of(m, gone, kept, &k), s = side_of(m, kept, gone, &j);
    if (t < 0 || s < 0 || (what == 1 && !m->edge[t][k])) return 0;
    if (in_common(m, gone, kept) != 2) return 0;
    double allowed = LONG*m->want, worst = 1.0, then = 1.0; allowed *= allowed;
    for (int i = 0; i < m->ofs[gone]; i++) {
        int at = m->of[gone][i]; const int *f = m->f[at]; double q = shape(m->p[f[0]], m->p[f[1]], m->p[f[2]]);
        if (q < worst) worst = q;
        if (at == t || at == s) continue;
        const double *x[3]; double n[3];
        for (int c = 0; c < 3; c++) {
            x[c] = m->p[f[c] == gone ? kept : f[c]];
            if (f[c] != gone && apart2(m->p[f[c]], m->p[kept]) > allowed) return 0;
        }
        q = shape(x[0], x[1], x[2]); if (q < then) then = q;
        normal(m->p[f[0]], m->p[f[1]], m->p[f[2]], n);
        if (!fits(m, x[0], x[1], x[2], n, 0.5)) return 0;
    }
    if (then < 0.15 && then < worst) return 0;
    if (what == 1) {            /* the edge stays where it was */
        int far = next[0] == kept ? next[1] : next[0]; double line[3][3], x[3];
        memcpy(line[0], m->p[far], sizeof x); memcpy(line[1], m->p[kept], sizeof x); memcpy(line[2], line[1], sizeof x);
        closest((const double (*)[3])line, m->p[gone], x);
        if (apart2(x, m->p[gone]) > m->allow*m->allow) return 0;
    } else {                    /* a tip, such as that of a nose, is no edge but stays too */
        double best = INFINITY, x[3], tri[3][3];
        for (int i = 0; i < m->ofs[gone]; i++) {
            int at = m->of[gone][i]; const int *f = m->f[at];
            if (at == t || at == s) continue;
            for (int c = 0; c < 3; c++) memcpy(tri[c], m->p[f[c] == gone ? kept : f[c]], sizeof x);
            closest((const double (*)[3])tri, m->p[gone], x);
            double d = apart2(x, m->p[gone]); if (d < best) best = d;
        }
        if (best > m->allow*m->allow) return 0;
    }
    merge(m, gone, kept);
    return 1;
}

/* Turn the side from a to b to the other diagonal of its two triangles. */
static void exchange(Mesh *m, int a, int b)
{
    int k, j, t = side_of(m, a, b, &k), s = side_of(m, b, a, &j), c = m->f[t][(k + 2)%3], d = m->f[s][(j + 2)%3];
    unsigned char bc = m->edge[t][(k + 1)%3], ca = m->edge[t][(k + 2)%3], ad = m->edge[s][(j + 1)%3], db = m->edge[s][(j + 2)%3];
    leave(m, a, t); leave(m, b, s);
    m->f[t][0] = c; m->f[t][1] = d; m->f[t][2] = b; m->edge[t][0] = 0; m->edge[t][1] = db; m->edge[t][2] = bc;
    m->f[s][0] = d; m->f[s][1] = c; m->f[s][2] = a; m->edge[s][0] = 0; m->edge[s][1] = ca; m->edge[s][2] = ad;
    join(m, d, t); join(m, c, s);
}

/* The same where that gives the wider angles, if the skin stays where it is. */
static int turn(Mesh *m, int a, int b)
{
    int k, j, t = side_of(m, a, b, &k), s = side_of(m, b, a, &j), at;
    if (t < 0 || s < 0 || m->edge[t][k]) return 0;
    int c = m->f[t][(k + 2)%3], d = m->f[s][(j + 2)%3];
    const double *A = m->p[a], *B = m->p[b], *C = m->p[c], *D = m->p[d]; double u[3], v[3], n[3], o[3];
    if (c == d || side_of(m, c, d, &at) >= 0 || side_of(m, d, c, &at) >= 0) return 0;
    if (apart2(C, D) > LONG*LONG*m->want*m->want && apart2(C, D) > apart2(A, B)) return 0;
    less(A, C, u); less(B, C, v); double one = atan2(sqrt(fmax(0, dot(u, u)*dot(v, v) - dot(u, v)*dot(u, v))), dot(u, v));
    less(A, D, u); less(B, D, v); double two = atan2(sqrt(fmax(0, dot(u, u)*dot(v, v) - dot(u, v)*dot(u, v))), dot(u, v));
    if (one + two < 3.14159265 + 1e-3) return 0;
    normal(A, B, C, n); normal(B, A, D, o); double same = dot(n, o);
    if (same < 0.7) return 0;
    for (int i = 0; i < 3; i++) n[i] += o[i];
    unit(n);
    if (!fits(m, C, D, B, n, 0.6) || !fits(m, D, C, A, n, 0.6)) return 0;
    if (same < 1 - 1e-9) {
        double x[3], y[3]; for (int i = 0; i < 3; i++) x[i] = 0.5*(C[i] + D[i]);
        if (nearest(&m->skin, x, n, 0, m->allow, y) == INFINITY) return 0;
    }
    exchange(m, a, b);
    return 1;
}

/* CAD files hold triangles with next to no height, whose direction is rounding noise. Before the edges are
 * marked, those lower than ``tiny`` go into the ones beside them. */
static double height(const Mesh *m, int a, int b, int c)
{
    double n[3], twice = normal(m->p[a], m->p[b], m->p[c], n);
    return twice/sqrt(fmax(fmax(apart2(m->p[a], m->p[b]), apart2(m->p[b], m->p[c])), 1e-300 + apart2(m->p[c], m->p[a])));
}
static int may_merge(const Mesh *m, int gone, int kept, double tiny)
{
    if (in_common(m, gone, kept) != 2) return 0;
    for (int i = 0; i < m->ofs[gone]; i++) {
        const int *f = m->f[m->of[gone][i]]; double n[3], o[3]; const double *x[3];
        if (f[0] == kept || f[1] == kept || f[2] == kept || height(m, f[0], f[1], f[2]) < tiny) continue;
        for (int c = 0; c < 3; c++) x[c] = m->p[f[c] == gone ? kept : f[c]];
        normal(m->p[f[0]], m->p[f[1]], m->p[f[2]], n); normal(x[0], x[1], x[2], o);
        if (dot(n, o) < 0.9) return 0;
    }
    return 1;
}
static void tidy(Mesh *m, double tiny)
{
    for (int again = 0, changed = 1; again < 20 && changed && !m->failed && !*m->stop; again++) {
        changed = 0;
        for (int i = 0; i < m->faces; i++) {
            const int *f = m->f[i]; double least = INFINITY, most = 0; int low = 0, high = 0, at, j;
            if (f[0] < 0) continue;
            double flat = height(m, f[0], f[1], f[2]);
            if (flat >= tiny) continue;
            for (int k = 0; k < 3; k++) {
                double d = apart2(m->p[f[k]], m->p[f[(k + 1)%3]]);
                if (d < least) {least = d; low = k;}
                if (d > most) {most = d; high = k;}
            }
            int a = f[low], b = f[(low + 1)%3];
            if (least < 4*tiny*tiny) {
                if (may_merge(m, a, b, tiny)) {merge(m, a, b); changed = 1; continue;}
                if (may_merge(m, b, a, tiny)) {merge(m, b, a); changed = 1; continue;}
            }
            a = f[high]; b = f[(high + 1)%3]; int c = f[(high + 2)%3], s = side_of(m, b, a, &j);
            if (s < 0) continue;
            int d = m->f[s][(j + 2)%3];
            if (c == d || side_of(m, c, d, &at) >= 0 || side_of(m, d, c, &at) >= 0) continue;
            if (fmin(height(m, c, d, b), height(m, d, c, a)) <= flat) continue;
            m->part[i] = m->part[s];
            exchange(m, a, b); changed = 1;
        }
    }
}

/* Move a point to the middle of what surrounds it, along the skin or along its edge. */
static void settle(Mesh *m, int v)
{
    int next[2], what = m->ofs[v] ? kind(m, v, next) : 2; double x[3] = {0, 0, 0}, n[3], y[3], sum = 0;
    if (what == 2) return;
    if (what == 1) {
        const double *a = m->p[next[0]], *b = m->p[next[1]], *p = m->p[v];
        double one = sqrt(apart2(a, p)), two = sqrt(apart2(b, p)), by = 0.5*(one - two);   /* > 0: toward a */
        const double *to = by > 0 ? a : b; double long_ = by > 0 ? one : two; by = fabs(by);
        if (by < 0.02*m->want) return;
        for (int c = 0; c < 3; c++) x[c] = p[c] + (to[c] - p[c])*by/long_;
        less(b, a, n); unit(n);
        if (nearest(&m->lines, x, n, 1, m->allow, y) == INFINITY) return;
    } else {
        middle_of(m, v, n);
        for (int i = 0; i < m->ofs[v]; i++) {
            const int *f = m->f[m->of[v][i]]; double o[3], w = normal(m->p[f[0]], m->p[f[1]], m->p[f[2]], o);
            for (int c = 0; c < 3; c++) x[c] += w*(m->p[f[0]][c] + m->p[f[1]][c] + m->p[f[2]][c])/3.0;
            sum += w;
        }
        if (sum <= 0) return;
        for (int c = 0; c < 3; c++) x[c] = x[c]/sum - m->p[v][c];
        double up = dot(x, n);
        for (int c = 0; c < 3; c++) x[c] = m->p[v][c] + x[c] - up*n[c];
        if (nearest(&m->skin, x, n, 0, 2*m->allow, y) == INFINITY) return;
    }
    double worst = 1, then = 1;
    for (int i = 0; i < m->ofs[v]; i++) {
        const int *f = m->f[m->of[v][i]]; const double *q[3]; double o[3];
        for (int c = 0; c < 3; c++) q[c] = f[c] == v ? y : m->p[f[c]];
        double s = shape(m->p[f[0]], m->p[f[1]], m->p[f[2]]), after = shape(q[0], q[1], q[2]);
        if (s < worst) worst = s;
        if (after < then) then = after;
        normal(m->p[f[0]], m->p[f[1]], m->p[f[2]], o);
        if (!fits(m, q[0], q[1], q[2], o, 0.6)) return;
    }
    if (then < 0.5 && then < worst) return;
    memcpy(m->p[v], y, sizeof y);
}

typedef struct {int a, b; double long2;} Side;
static int by_length(const void *x, const void *y)
{
    const Side *a = x, *b = y;
    if (a->long2 != b->long2) return a->long2 < b->long2 ? -1 : 1;
    return a->a != b->a ? (a->a < b->a ? -1 : 1) : (a->b > b->b) - (a->b < b->b);
}
/* All sides from ``low`` to ``high`` long, the shortest first. */
static Side *sides_of(Mesh *m, double low, double high, int *count)
{
    Side *all = malloc((size_t)(3*m->faces/2 + 3)*sizeof *all); int n = 0;
    *count = 0;
    if (!all) {m->failed = 1; return NULL;}
    for (int i = 0; i < m->faces; i++) if (m->f[i][0] >= 0) for (int k = 0; k < 3; k++) {
        int a = m->f[i][k], b = m->f[i][(k + 1)%3];
        if (a > b) continue;
        double d = apart2(m->p[a], m->p[b]);
        if (d >= low*low && d <= high*high && n < 3*m->faces/2 + 3) {all[n].a = a; all[n].b = b; all[n++].long2 = d;}
    }
    qsort(all, (size_t)n, sizeof *all, by_length);
    *count = n; return all;
}
#define GOING (!m->failed && !*m->stop)

static void split_long(Mesh *m, double most)
{
    for (int again = 0; again < 40 && GOING; again++) {
        int count; Side *all = sides_of(m, most, INFINITY, &count);
        for (int i = count - 1; i >= 0 && GOING; i--) split(m, all[i].a, all[i].b);
        free(all);
        if (!count) return;
    }
}
static void turn_all(Mesh *m)
{
    for (int again = 0; again < 12 && GOING; again++) {
        int count, turned = 0; Side *all = sides_of(m, 0, INFINITY, &count);
        for (int i = count - 1; i >= 0 && GOING; i--) turned += turn(m, all[i].a, all[i].b);
        free(all);
        if (turned <= count/500) return;
    }
}
static void close_short(Mesh *m)
{
    for (int again = 0; again < 12 && GOING; again++) {
        int count, closed = 0; Side *all = sides_of(m, 0, SHORT*m->want, &count);
        for (int i = 0; i < count && GOING; i++) {
            int a = all[i].a, b = all[i].b, at;
            if (side_of(m, a, b, &at) < 0) continue;
            int first = kind(m, a, NULL) <= kind(m, b, NULL);
            if (close_up(m, first ? a : b, first ? b : a) || close_up(m, first ? b : a, first ? a : b)) closed++;
        }
        free(all);
        if (closed <= count/100) return;
    }
}

/* Triangles between points of round skin lie inside it. Raise the points, so that they lie on it on average. */
static void raise(Mesh *m)
{
    double *off = calloc((size_t)m->faces + 1, sizeof *off), (*by)[3] = calloc((size_t)m->points + 1, sizeof *by);
    if (!off || !by) {m->failed = 1; free(off); free(by); return;}
    for (int i = 0; i < m->faces; i++) if (m->f[i][0] >= 0) {
        double n[3], x[3], y[3], way[3];
        normal(m->p[m->f[i][0]], m->p[m->f[i][1]], m->p[m->f[i][2]], n);
        for (int c = 0; c < 3; c++) x[c] = (m->p[m->f[i][0]][c] + m->p[m->f[i][1]][c] + m->p[m->f[i][2]][c])/3.0;
        if (nearest(&m->skin, x, n, 0, 2*m->want, y) == INFINITY) continue;
        less(y, x, way); off[i] = 0.75*dot(way, n);         /* three quarters of that at the middle, on average */
    }
    for (int v = 0; v < m->points; v++) {
        int next[2], what = m->ofs[v] ? kind(m, v, next) : 2; double sum = 0, area = 0, n[3], x[3], y[3];
        for (int side = 0; what == 1 && side < 2; side++) {     /* the same for the sides of a round edge */
            const double *to = m->p[next[side]];
            less(to, m->p[v], n); double w = unit(n);
            for (int c = 0; c < 3; c++) x[c] = 0.5*(m->p[v][c] + to[c]);
            if (nearest(&m->lines, x, n, 1, 2*m->want, y) == INFINITY) continue;
            for (int c = 0; c < 3; c++) by[v][c] += 2/3.0*w*(y[c] - x[c]);
            area += w;
        }
        if (what == 1) for (int c = 0; c < 3; c++) by[v][c] = area > 0 ? by[v][c]/area : 0;
        if (what) continue;
        for (int i = 0; i < m->ofs[v]; i++) {
            const int *f = m->f[m->of[v][i]]; double w = normal(m->p[f[0]], m->p[f[1]], m->p[f[2]], n);
            sum += w*off[m->of[v][i]]; area += w;
        }
        middle_of(m, v, n);
        for (int c = 0; c < 3 && area > 0; c++) by[v][c] = sum/area*n[c];
    }
    for (int v = 0; v < m->points; v++) for (int c = 0; c < 3; c++) m->p[v][c] += by[v][c];
    free(off); free(by);
}

EXPORT void fw_mesh_free(Mesh *m)
{
    if (!m) return;
    for (int i = 0; i < m->points; i++) free(m->of[i]);
    free(m->p); free(m->f); free(m->part); free(m->edge); free(m->of); free(m->ofs); free(m->of_room);
    Tree *both[2] = {&m->skin, &m->lines};
    for (int i = 0; i < 2; i++) {free(both[i]->corner); free(both[i]->along); free(both[i]->order); free(both[i]->box);}
    free(m);
}

/* points (n, 3), faces (count, 3), part (count): the numbers of the skin. ``sharp`` is the cosine of the turn
 * that makes an edge. Returns NULL without memory, after *stop, or where the skin is not closed (*open = 1). */
EXPORT Mesh *fw_mesh(const double *points, int n, const int *faces, int count, const int *part, double want,
                     double allow, double sharp, int rounds, volatile const int *stop, int *open, int *out_points, int *out_faces)
{
    Mesh *m = calloc(1, sizeof *m);
    *open = 0;
    if (!m) return NULL;
    m->want = want; m->allow = allow; m->sharp = sharp; m->stop = stop;
    for (int i = 0; i < n && !m->failed; i++) new_point(m, points + 3*i);
    for (int i = 0; i < count && !m->failed; i++) new_face(m, faces[3*i], faces[3*i + 1], faces[3*i + 2], part[i], 0, 0, 0);
    if (m->failed) {fw_mesh_free(m); return NULL;}
    for (int i = 0; i < count; i++) for (int k = 0; k < 3; k++) {
        int at; if (side_of(m, m->f[i][(k + 1)%3], m->f[i][k], &at) < 0) *open = 1;
    }
    if (!*open) tidy(m, 0.05*allow);
    for (int i = 0; i < count && !*open; i++) for (int k = 0; k < 3 && m->f[i][0] >= 0; k++) {
        int a = m->f[i][k], b = m->f[i][(k + 1)%3], at, t = side_of(m, b, a, &at); double u[3], v[3];
        if (a > b) continue;
        double flat = fmin(normal(m->p[m->f[i][0]], m->p[m->f[i][1]], m->p[m->f[i][2]], u),
                           normal(m->p[m->f[t][0]], m->p[m->f[t][1]], m->p[m->f[t][2]], v));
        if (m->part[i] != m->part[t] || (flat > 0 && dot(u, v) < sharp)) m->edge[i][k] = m->edge[t][at] = 1;
    }
    if (*open) {fw_mesh_free(m); return NULL;}
    split_long(m, LONG*want);           /* so far the skin is the given one, in small pieces */
    double (*skin)[3][3] = malloc((size_t)(m->faces + 1)*sizeof *skin), (*line)[3][3] = malloc((size_t)(3*m->faces/2 + 2)*sizeof *line);
    int lines = 0;
    if (!skin || !line || !GOING) {free(skin); free(line); fw_mesh_free(m); return NULL;}
    int drawn = 0;
    for (int i = 0; i < m->faces; i++) if (m->f[i][0] >= 0) {
        for (int k = 0; k < 3; k++) {
            const double *a = m->p[m->f[i][k]], *b = m->p[m->f[i][(k + 1)%3]];
            memcpy(skin[drawn][k], a, sizeof skin[0][0]);
            if (m->edge[i][k] && m->f[i][k] < m->f[i][(k + 1)%3]) {
                memcpy(line[lines][0], a, sizeof skin[0][0]); memcpy(line[lines][1], b, sizeof skin[0][0]);
                memcpy(line[lines][2], b, sizeof skin[0][0]); lines++;
            }
        }
        drawn++;
    }
    int planted = plant(&m->skin, skin, drawn, 0) & plant(&m->lines, line, lines, 1);
    if (!planted) {fw_mesh_free(m); return NULL;}
    for (int round = 0; round < rounds && GOING; round++) {
        split_long(m, LONG*want); turn_all(m); close_short(m); turn_all(m);
        for (int again = 0; again < 3 && GOING; again++) for (int v = 0; v < m->points; v++) settle(m, v);
        turn_all(m);
    }
    split_long(m, 1.05*LONG*want); turn_all(m);
    for (int v = 0; v < m->points && GOING; v++) settle(m, v);
    if (rounds > 0) raise(m);
    if (!GOING) {fw_mesh_free(m); return NULL;}
    *out_points = *out_faces = 0;
    for (int i = 0; i < m->points; i++) if (m->ofs[i]) ++*out_points;
    for (int i = 0; i < m->faces; i++) if (m->f[i][0] >= 0) ++*out_faces;
    return m;
}

EXPORT int fw_mesh_take(const Mesh *m, double *points, int *faces, int *part)
{
    int *number = malloc((size_t)m->points*sizeof *number), n = 0, count = 0;
    if (!number) return 1;
    for (int i = 0; i < m->points; i++) if (m->ofs[i]) {memcpy(points + 3*n, m->p[i], 3*sizeof *points); number[i] = n++;}
    for (int i = 0; i < m->faces; i++) if (m->f[i][0] >= 0) {
        for (int k = 0; k < 3; k++) faces[3*count + k] = number[m->f[i][k]];
        part[count++] = m->part[i];
    }
    free(number); return 0;
}

extern const double SEVEN[7][4];        /* points of a triangle with their weights, in full_wave.c */

/* How far outside the seven points of some triangles the given skin lies: out (count, 7). */
EXPORT void fw_mesh_beside(const Mesh *m, const double *corners, int count, double *out)
{
    for (int i = 0; i < count; i++) {
        const double *a = corners + 9*i, *b = a + 3, *c = b + 3; double n[3], x[3], y[3], way[3];
        normal(a, b, c, n);
        for (int at = 0; at < 7; at++) {
            for (int k = 0; k < 3; k++) x[k] = SEVEN[at][0]*a[k] + SEVEN[at][1]*b[k] + SEVEN[at][2]*c[k];
            out[7*i + at] = 0.0;
            if (nearest(&m->skin, x, n, 0, 2*m->want, y) < INFINITY) {less(y, x, way); out[7*i + at] = dot(way, n);}
        }
    }
}

/* The first triangle that comes nearer than ``reach`` to one of another part, or -1; -2 without memory. */
EXPORT int fw_contact(const double *corners, int count, const int *part, double reach)
{
    Tree t = {0}; int found = -1;
    double (*own)[3][3] = malloc((size_t)(count + 1)*sizeof *own);
    if (!own) return -2;
    memcpy(own, corners, (size_t)count*sizeof *own);
    if (!plant(&t, own, count, 0)) found = -2;
    for (int i = 0; i < count && found == -1; i++) for (int k = 0; k < 4 && found == -1; k++) {
        double p[3]; int stack[128], top = 0;
        for (int c = 0; c < 3; c++) p[c] = k < 3 ? own[i][k][c] : (own[i][0][c] + own[i][1][c] + own[i][2][c])/3.0;
        stack[top++] = 0;
        while (top && found == -1) {
            const Box *b = t.box + stack[--top];
            if (box_apart(b, p) > reach*reach) continue;
            if (b->left >= 0) {stack[top++] = b->left; stack[top++] = b->right; continue;}
            for (int j = b->first; j < b->first + b->count; j++) {
                double x[3];
                if (part[t.order[j]] == part[i]) continue;
                closest((const double (*)[3])own[t.order[j]], p, x);
                if (apart2(x, p) < reach*reach) found = i;
            }
        }
    }
    free(own); free(t.along); free(t.order); free(t.box);
    return found;
}
