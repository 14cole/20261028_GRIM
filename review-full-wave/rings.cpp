// Fourier coefficients of the impedance residual for electric and magnetic
// azimuthal or axial point dipoles. Distances in free-space wavelengths, exp(-i
// wt).
#include <algorithm>
#include <cmath>
#include <complex>
using C = std::complex<double>;
const double pi = 3.14159265358979323846, k = 2 * pi;
const C I(0, 1);
extern "C" void rings(int n, int ns, int modes, double *tests, double *sources,
                      double zr, double zi, int nq, double *xi, double *wi,
                      C *A) {
  C z(zr, zi);
#pragma omp parallel for schedule(dynamic)
  for (int j = 0; j < n; j++) {
    auto t = tests + j * 4;
    double r = t[0], nr = t[2], nz = t[3];
    for (int s = 0; s < ns; s++) {
      double a = sources[s * 3], h = t[1] - sources[s * 3 + 1];
      double l = std::hypot(r - a, h);
      double delta = std::max(1e-15, l / std::sqrt(r * a));
      bool axial = sources[s * 3 + 2] != 0;
      C val[4][40] = {};
      // Resolve the near-field peak with geometric panels in azimuth.
      for (double left = 0; left < pi;) {
        double right = std::min({pi, pi / 3 + left, std::max(2 * left, delta)});
        double width = right - left;
        for (int q = 0; q < nq; q++) {
          double p = left + width * xi[q], co = std::cos(p), si = std::sin(p),
                 sh = std::sin(.5 * p);
          double u = 2 * sh * sh;
          double d = std::sqrt(l * l + 2 * r * a * u), v = 1 / (k * d);
          C G = C(std::cos(k * d), std::sin(k * d)) *
                (wi[q] * width / (4 * pi * pi * d));
          C af = G * C(1 - v * v, v),
            bf = G * C(3 * v * v - 1, -3 * v) / (d * d), cf = G * C(1, v) / d;
          C et = -si * (nz * af + r * (nz * ((r - a) + a * u) - nr * h) * bf);
          C ep = co * af + r * a * si * si * bf;
          C ht = -(nz * h * co + nr * ((r - a) - r * u)) * cf;
          C hp = -h * si * cf;
          C at = I * (et + z * hp), ap = ep - z * ht, bt = -ht + z * ep,
            bp = -I * (hp + z * et);
          if (axial) {
            et = -nr * af + h * (nz * ((r - a) + a * u) - nr * h) * bf;
            ep = -a * si * h * bf;
            ht = -nz * a * si * cf;
            hp = -((r - a) + a * u) * cf;
            at = et + z * hp;
            ap = I * (ep - z * ht);
            bt = I * (-ht + z * ep);
            bp = -hp - z * et;
          }
          double c = 1, b = 0;
          for (int m = 0; m < modes; m++) {
            double u0 = axial ? c : b, u1 = axial ? b : c;
            val[0][m] += u0 * at;
            val[1][m] += u1 * bt;
            val[2][m] += u1 * ap;
            val[3][m] += u0 * bp;
            double y = c * co - b * si;
            b = b * co + c * si;
            c = y;
          }
        }
        left = right;
      }
      for (int m = 0; m < modes; m++)
        for (int l = 0; l < 4; l++)
          A[((m * 2 * n + j + (l / 2) * n) * 2 * ns + s + (l % 2) * ns)] =
              val[l][m];
    }
  }
}
