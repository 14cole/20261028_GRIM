#include "kernel.cpp"
extern "C" void paired(int nt, V *points, int *idx, double *scale, int ne,
                       int nr, C *T, C *K, C *H) {
  fill_matrix<false>(nt, points, idx, scale, ne, 0, T, K, H, nr, 0);
}
