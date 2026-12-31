/* Load each real library and exercise the remesher, all matrix rows and waves.
   No GRIM compilation unit is included or recompiled into this harness. */
#include <cpuid.h>
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#ifdef _WIN32
#include <windows.h>
#define OPEN(name) LoadLibraryA(name)
#define SYMBOL(handle, name) GetProcAddress(handle, name)
#else
#include <dlfcn.h>
#define OPEN(name) dlopen(name, RTLD_NOW)
#define SYMBOL(handle, name) dlsym(handle, name)
#endif
#define CHECK(t)                                                                                 \
    do {                                                                                         \
        if (!(t)) {                                                                              \
            fprintf(stderr, "failed line %d: %s\n", __LINE__, #t);                               \
            return 1;                                                                            \
        }                                                                                        \
    } while (0)
#define LOAD(name, rt, ...)                                                                      \
    rt (*name)(__VA_ARGS__) = (rt (*)(__VA_ARGS__))SYMBOL(lib, #name);                           \
    CHECK(name)
typedef struct {
    float re, im;
} Single;
typedef struct {
    double re, im;
} Two;
int main(int argc, char **argv) {
    CHECK(argc == 4);
    unsigned a, b, c, d;
    int avx = __get_cpuid(1, &a, &b, &c, &d) && ((c >> 28) & 1);
    int avx2 = __get_cpuid_count(7, 0, &a, &b, &c, &d) && ((b >> 5) & 1);
    if (atoi(argv[3]) == 1)
        CHECK(!avx2 && !avx);
    void *lib = OPEN(argv[1]);
    CHECK(lib);
    LOAD(fw_sources, const char *, void);
    LOAD(fw_mesh, void *, const double *, int, const int *, int, const int *, double, double,
         double, int, volatile const int *, int *, int *, int *);
    LOAD(fw_mesh_take, int, const void *, double *, int *, int *);
    LOAD(fw_mesh_free, void, void *);
    LOAD(fw_contact, int, const double *, int, const int *, double);
    LOAD(fw_points, void, const double *, int);
    LOAD(fw_rows, int, const double *, int64_t, const int32_t *, const int32_t *, const double *,
         const int64_t *, int64_t, const int32_t *, const int32_t *, int64_t, double, double,
         Single *);
    LOAD(fw_waves, void, const double *, int64_t, const int32_t *, const int32_t *,
         const double *, const double *, const double *, const double *, int64_t, int64_t, double,
         double, Two *, Single *);
    const double vertices[] = {0, 0, 0, .2, 0, 0, 0, .2, 0, 0, 0, .2};
    const int faces[] = {0, 2, 1, 0, 1, 3, 1, 2, 3, 2, 0, 3};
    int part[4] = {0}, stop = 0, open = 0, n = 0, t = 0;
    void *mesh =
        fw_mesh(vertices, 4, faces, 4, part, .06, .0018, .92718, 6, &stop, &open, &n, &t);
    CHECK(mesh && !open && n > 4 && t == 2 * n - 4);
    double *points = calloc(3 * n, sizeof(double));
    int *tri = calloc(t * 3, sizeof(int)), *ids = calloc(t, sizeof(int));
    CHECK(points && tri && ids && !fw_mesh_take(mesh, points, tri, ids));
    fw_mesh_free(mesh);
    double volume = 0;
    for (int k = 0; k < t * 3; k++)
        CHECK(tri[k] >= 0 && tri[k] < n);
    for (int k = 0; k < t; k++) {
        double *p = points + 3 * tri[3 * k], *q = points + 3 * tri[3 * k + 1],
               *r = points + 3 * tri[3 * k + 2];
        for (int i = 0; i < 3; i++)
            volume +=
                p[i] * (q[(i + 1) % 3] * r[(i + 2) % 3] - q[(i + 2) % 3] * r[(i + 1) % 3]) / 6;
    }
    CHECK(fabs(volume - .008 / 6) < .0002);
    free(points);
    free(tri);
    free(ids);
    /* A second closed component 2 m away forces the far kernel to contribute to
       the matrix. All pairs on the original tetrahedron use near quadrature. */
    double corners[72], coat[48] = {0};
    int32_t e[24], m[24], re[24], rm[24];
    int64_t wanted[] = {0, 1, 2, 3, 4, 5, 6, 7};
    int coated = atoi(argv[2]), cols = coated ? 24 : 12;
    for (int i = 0; i < 24; i++) {
        memcpy(corners + 3 * i, vertices + 3 * faces[i % 12], 3 * sizeof(double));
        if (i >= 12)
            corners[3 * i] += 2.;
        int j = i % 12 / 3 * 3, u = faces[j + (i + 1) % 3], v = faces[j + (i + 2) % 3];
        int lo = u < v ? u : v, hi = u < v ? v : u;
        re[i] = 6 * (i / 12) + lo * (7 - lo) / 2 + hi - lo - 1;
        rm[i] = re[i] + 12;
        e[i] = (u < v ? 1 : -1) * (re[i] + 1);
        m[i] = (u < v ? 1 : -1) * (rm[i] + 1);
    }
    /* z = 0.5, above the auxiliary loss floor, so z/2 and 1/(2z). */
    for (int i = 0; i < 8; i++) {
        coat[6 * i] = .25;
        coat[6 * i + 2] = 1;
    }
    CHECK(fw_contact(corners, 4, part, .000001) == -1);
    /* Same fourth-order Gauss rule toward each side as _toward_the_sides(4). */
    const double x[] = {.06943184420297371, .33000947820757187, .6699905217924281,
                        .9305681557970262};
    const double w[] = {.1739274225687269, .3260725774312731, .3260725774312731,
                        .1739274225687269};
    double rule[48][4];
    int pos = 0;
    for (int side = 0; side < 3; side++)
        for (int i = 0; i < 4; i++)
            for (int j = 0; j < 4; j++) {
                double *r = rule[pos++], rad = 1 - (1 - x[i]) * (1 - x[i]);
                for (int q = 0; q < 3; q++)
                    r[q] = (1 - rad) / 3;
                r[side] += rad * (1 - x[j]);
                r[(side + 1) % 3] += rad * x[j];
                r[3] = 2. / 3 * rad * 2 * (1 - x[i]) * w[i] * w[j];
            }
    fw_points(&rule[0][0], 48);
    Single matrix[576] = {0}, rhs[96] = {0};
    Two waves[96] = {0};
    const double dirs[] = {1, 0, 0, 0, 1, 0}, vpol[] = {0, 0, 1, 0, 0, 1},
                 hpol[] = {0, 1, 0, -1, 0, 0};
    CHECK(!fw_rows(corners, 8, e, coated ? m : NULL, coated ? coat : NULL, wanted, 8, re,
                   coated ? rm : NULL, cols, 10, .05, matrix));
    fw_waves(corners, 8, e, coated ? m : NULL, coated ? coat : NULL, dirs, vpol, hpol, 2, cols,
             10, .05, waves, rhs);
    double norm[3] = {0};
    for (int i = 0; i < cols * cols; i++)
        norm[0] += matrix[i].re * matrix[i].re + matrix[i].im * matrix[i].im;
    for (int i = 0; i < 4 * cols; i++) {
        norm[1] += rhs[i].re * rhs[i].re + rhs[i].im * rhs[i].im;
        norm[2] += waves[i].re * waves[i].re + waves[i].im * waves[i].im;
    }
    for (int i = 0; i < 3; i++)
        CHECK(isfinite(norm[i]) && norm[i] > 0);
    double far_norm = 0.;
    for (int i = 0; i < 6; i++)
        for (int j = 6; j < 12; j++) {
            Single z = matrix[i * cols + j];
            far_norm += z.re * z.re + z.im * z.im;
        }
    CHECK(far_norm > 0 && isfinite(far_norm));
    FILE *out = fopen("values.bin", "wb");
    CHECK(out);
    CHECK(fwrite(matrix, sizeof(Single), cols * cols, out) == (size_t)cols * cols);
    CHECK(fwrite(rhs, sizeof(Single), cols * 4, out) == (size_t)cols * 4);
    CHECK(fwrite(waves, sizeof(Two), cols * 4, out) == (size_t)cols * 4);
    CHECK(!fclose(out));
    printf("%s %d %d %d %d %d %.12g %.12g %.12g %.12g\n", fw_sources(), avx, avx2, n, t, cols,
           volume, norm[0], norm[1], norm[2]);
    return 0;
}
