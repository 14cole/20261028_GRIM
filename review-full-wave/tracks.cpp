// Direct 3-D impedance testing of electric dipoles and their magnetic duals.
// Each source curve has its own center and frame. There is no global body axis.
#include <algorithm>
#include <cmath>
#include <complex>
using C = std::complex<double>;
constexpr double pi = 3.14159265358979323846, k = 2 * pi;
struct Vec {
  double x, y, z;
  Vec operator+(Vec b) const { return {x + b.x, y + b.y, z + b.z}; }
  Vec operator-(Vec b) const { return {x - b.x, y - b.y, z - b.z}; }
  Vec operator*(double s) const { return {x * s, y * s, z * s}; }
  double dot(Vec b) const { return x * b.x + y * b.y + z * b.z; }
  Vec cross(Vec b) const {
    return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x};
  }
};
struct Site {
  Vec x, t, b;
};
struct Source {
  Vec x, e, f;
  double a, kind, degree;
};
extern "C" void assemble3(int n, int ns, int ncol, Site *test, Source *src,
                          double zr, double zi, int nq, double *xi, double *wi,
                          C *A, int far) {
  const C Z(zr, zi);
#pragma omp parallel for schedule(dynamic, 2)
  for (int j = 0; j < n; j++) {
    auto y = test[j];
    int idx = 0;
    for (int si = 0; si < ns; si++) {
      auto s = src[si];
      const int m = int(s.degree), kind = int(s.kind);
      const bool line = kind >= 2;
      const int num = line ? m + 1 : 2 * m + 1;
      const Vec axis = s.e.cross(s.f);
      const Vec h = y.x - s.x;
      double a = s.a, p0 = 0, width = 1;
      if (!far) {
        if (line) {
          p0 = std::clamp(h.dot(s.e) / a, -1., 1.);
          Vec v = h - s.e * (p0 * a);
          width = std::sqrt(v.dot(v)) / a;
        } else {
          const double x = h.dot(s.e), w = h.dot(s.f), r = std::hypot(x, w);
          p0 = std::atan2(w, x);
          width = std::hypot(r - a, h.dot(axis)) /
                  std::sqrt(std::max(1.e-20, r * a));
        }
      }
      C v[4][65] = {};
      auto add = [&](double p, double wt) {
        const double co = line ? 1. : std::cos(p), sn = line ? 0. : std::sin(p);
        const Vec position = line ? s.e * (a * p) : (s.e * co + s.f * sn) * a;
        const Vec moment = kind == 0   ? s.f * co - s.e * sn
                           : kind == 1 ? axis
                           : kind == 2 ? s.e
                           : kind == 3 ? s.f
                                       : axis;
        C q[4];
        if (far) {
          double phase = -k * y.x.dot(s.x + position);
          C g = C(std::cos(phase), std::sin(phase)) * (wt / (4 * pi));
          q[0] = g * moment.dot(y.t);
          q[1] = -g * moment.dot(y.b);
        } else {
          const Vec diff = h - position;
          const double d = std::sqrt(diff.dot(diff)), u = 1 / (k * d);
          const Vec r = diff * (1 / d), cross = r.cross(moment);
          const C G = C(std::cos(k * d), std::sin(k * d)) * (wt / (4 * pi * d));
          const C a0 = G * C(1 - u * u, u),
                  b0 = G * C(3 * u * u - 1, -3 * u) * r.dot(moment),
                  c0 = G * C(1, u);
          const C et = a0 * y.t.dot(moment) + b0 * y.t.dot(r),
                  ep = a0 * y.b.dot(moment) + b0 * y.b.dot(r);
          const C ht = c0 * y.t.dot(cross), hp = c0 * y.b.dot(cross);
          q[0] = et + Z * hp;
          q[1] = -ht + Z * ep;
          q[2] = ep - Z * ht;
          q[3] = -hp - Z * et;
        }
        double f[65];
        f[0] = 1;
        if (line) {
          f[1] = p;
          for (int l = 2; l <= m; l++)
            f[l] = ((2 * l - 1) * p * f[l - 1] - (l - 1) * f[l - 2]) / l;
        } else {
          double c = 1, b = 0;
          for (int l = 1; l <= m; l++) {
            double next = c * co - b * sn;
            b = b * co + c * sn;
            c = next;
            f[2 * l - 1] = c;
            f[2 * l] = b;
          }
        }
        for (int i = 0; i < (far ? 2 : 4); i++)
          for (int l = 0; l < num; l++)
            v[i][l] += q[i] * f[l];
      };
      if (far && !line) {
        for (int l = 0; l < 48; l++)
          add(2 * pi * l / 48, 1. / 48);
      } else {
        for (int sign : {-1, 1}) {
          double lim = line ? 1 - sign * p0 : pi;
          for (double left = 0; left < lim;) {
            double right =
                std::min({lim, left + (line ? 1. : pi / 2),
                          std::max(2.5 * left, std::max(width, 1.e-12))});
            for (int l = 0; l < nq; l++)
              add(p0 + sign * (left + xi[l] * (right - left)),
                  wi[l] * (right - left) / (line ? 2 : 2 * pi));
            left = right;
          }
        }
      }
      for (int i = 0; i < (far ? 2 : 4); i++) {
        C *row = A + ((far ? j : 2 * j + i / 2) * ncol + idx + (i % 2) * num);
        std::copy_n(v[i], num, row);
      }
      idx += 2 * num;
    }
  }
}
