/* Rays against the triangles of a body: which rays get away, and what the others meet first.
 *
 * Follows Occluder.crossings and Occluder.nearest (ghost_backend/geometry/occlusion.py), which
 * take over without this library: the same box test, triangle test and limits. Boxes are those of
 * TriangleTree: node i has the children 2i and 2i+1, the leaves start at ``base``, and an unused
 * node is NaN. The triangles lie in the order of the leaves.
 */
#include <math.h>
#include <stdint.h>
#if defined(_WIN32)
#define EXPORT __declspec(dllexport)
#else
#define EXPORT __attribute__((visibility("default")))
#endif

#define DEEPEST 128         /* of the stack: two boxes a level, so far more than any tree has */

typedef struct {
    int64_t base;
    const double *low, *high;                    /* 2 base x 3 */
    const double *corner, *edge1, *edge2, *normal;       /* one row a leaf */
    double widen, parallel, same;       /* boxes grow by widen; facing below parallel is no hit; two
                                           hits nearer to each other than same lie at one place */
} Body;

typedef struct {const double *from, *along; double rate[3], least;} Ray;

static Ray ray_of(const double *from, const double *along, double least)
{
    Ray ray = {from, along, {0, 0, 0}, least};
    /* Parallel to a face: a huge rate, so that the box spans all distances or none. */
    for (int i = 0; i < 3; i++) ray.rate[i] = 1.0 / (fabs(along[i]) < 1e-15 ? 1e-300 : along[i]);
    return ray;
}

/* Whether the ray meets the box beyond ``least``, and where it comes in. */
static inline int meets_box(const Body *body, int64_t node, const Ray *ray, double *enter)
{
    const double *low = body->low + 3*node, *high = body->high + 3*node;
    double in = -INFINITY, out = INFINITY;
    if (low[0] != low[0]) return 0;
    for (int i = 0; i < 3; i++) {
        double one = (low[i] - (ray->from[i] + body->widen)) * ray->rate[i];
        double two = (high[i] - (ray->from[i] - body->widen)) * ray->rate[i];
        double first = one < two ? one : two, last = one < two ? two : one;
        if (first > in) in = first;
        if (last < out) out = last;
    }
    *enter = in;
    return out >= in && out >= ray->least;
}

/* In the order in which NumPy's einsum adds, so that both round alike. */
static inline double dot(const double *a, const double *b) {return a[0]*b[0] + a[2]*b[2] + a[1]*b[1];}

static inline void cross(const double *a, const double *b, double *out)
{
    out[0] = a[1]*b[2] - a[2]*b[1];
    out[1] = a[2]*b[0] - a[0]*b[2];
    out[2] = a[0]*b[1] - a[1]*b[0];
}

/* Whether the ray meets the triangle beyond ``least``: how far off, and if from its front. */
static inline int meets_triangle(const Body *body, int64_t leaf, const Ray *ray, double *distance, int *front)
{
    const double *corner = body->corner + 3*leaf, *normal = body->normal + 3*leaf;
    double facing = -dot(ray->along, normal), offset[3], across[3];
    if (!(fabs(facing) > body->parallel)) return 0;
    double inverse = 1.0 / facing;
    for (int i = 0; i < 3; i++) offset[i] = ray->from[i] - corner[i];
    *distance = dot(offset, normal) * inverse;
    if (!(*distance > ray->least)) return 0;
    cross(ray->along, body->edge2 + 3*leaf, across);
    double u = dot(offset, across) * inverse;
    if (!(u >= -1e-9)) return 0;
    cross(offset, body->edge1 + 3*leaf, across);
    double v = dot(across, ray->along) * inverse;
    if (!(v >= -1e-9 && 1.0 - u - v >= -1e-9)) return 0;
    *front = facing > 0.0;
    return 1;
}

/* clear[i] = 1 where ray i meets no triangle farther than least[i]. */
EXPORT void ghost_rays_clear(const Body *body, int64_t count, const double *from, const double *along,
                             const double *least, uint8_t *clear)
{
    for (int64_t i = 0; i < count; i++) {
        Ray ray = ray_of(from + 3*i, along + 3*i, least[i]);
        int64_t waiting[DEEPEST] = {1};
        int left = 1, front;
        double at;
        clear[i] = 1;
        while (left) {
            int64_t node = waiting[--left];
            if (!meets_box(body, node, &ray, &at)) continue;
            if (node < body->base) {
                waiting[left++] = 2*node + 1;
                waiting[left++] = 2*node;
            } else if (meets_triangle(body, node - body->base, &ray, &at, &front)) {
                clear[i] = 0;
                break;
            }
        }
    }
}

/* leaf[i] of the first triangle that ray i meets farther than least[i] (-1: none), at reach[i].
 * Of triangles at one place the one that faces the ray, then the nearest, then the first leaf. */
EXPORT void ghost_rays_nearest(const Body *body, int64_t count, const double *from, const double *along,
                               const double *least, int64_t *leaf, double *reach)
{
    for (int64_t i = 0; i < count; i++) {
        Ray ray = ray_of(from + 3*i, along + 3*i, least[i]);
        struct {int64_t node; double enter;} waiting[DEEPEST];
        int64_t found[2] = {-1, -1};             /* from behind, and from the front */
        double nearest[2] = {INFINITY, INFINITY}, at, other;
        int left = 0, front;
        if (meets_box(body, 1, &ray, &at)) {waiting[0].node = 1; waiting[0].enter = at; left = 1;}
        while (left) {
            int64_t node = waiting[--left].node;
            double first = nearest[0] < nearest[1] ? nearest[0] : nearest[1];
            if (waiting[left].enter > first + body->same) continue;
            if (node >= body->base) {
                int64_t one = node - body->base;
                if (meets_triangle(body, one, &ray, &at, &front)
                        && (at < nearest[front] || (at == nearest[front] && one < found[front]))) {
                    nearest[front] = at;
                    found[front] = one;
                }
                continue;
            }
            int here = meets_box(body, 2*node, &ray, &at), there = meets_box(body, 2*node + 1, &ray, &other);
            int swap = here && there && other < at;      /* the nearer box is looked at first */
            if (there && !swap) {waiting[left].node = 2*node + 1; waiting[left++].enter = other;}
            if (here) {waiting[left].node = 2*node; waiting[left++].enter = at;}
            if (swap) {waiting[left].node = 2*node + 1; waiting[left++].enter = other;}
        }
        double first = nearest[0] < nearest[1] ? nearest[0] : nearest[1];
        front = found[1] >= 0 && nearest[1] <= first + body->same;
        leaf[i] = found[front];
        reach[i] = nearest[front];
    }
}
