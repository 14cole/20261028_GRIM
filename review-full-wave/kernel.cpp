// Independent Galerkin tests. Wavelength coordinates, exp(-i wt).
#include <algorithm>
#include <cmath>
#include <complex>
#include <vector>
using C = std::complex<double>;
struct V {
  double x, y, z;
  V operator+(V b) const { return {x + b.x, y + b.y, z + b.z}; }
  V operator-(V b) const { return {x - b.x, y - b.y, z - b.z}; }
  V operator*(double a) const { return {x * a, y * a, z * a}; }
  double dot(V b) const { return x * b.x + y * b.y + z * b.z; }
  V cross(V b) const {
    return {y * b.z - z * b.y, z * b.x - x * b.z, x * b.y - y * b.x};
  }
  double len() const { return sqrt(dot(*this)); }
};
struct Q {
  V x;
  double w;
};
struct Tri {
  V v[3], n, mid, out[3], u[3];
  double area, h = 0, l[3];
  std::vector<Q> rule[5];
  // Split the triangle into four similar triangles, keeping the same RWG.
  void subdivide() {
    for (int i = 1; i <= 2; i++)
      for (Q a : rule[i]) {
        for (V b : v)
          rule[i + 2].push_back({(a.x + b) * .5, a.w * .25});
        rule[i + 2].push_back({(mid * 3 - a.x) * .5, a.w * .25});
      }
  }
  void add(int p, double a, double b, double w, int count = 3) {
    for (int i = 0; i < count; i++) {
      V x = v[i] * a + v[(i + 1) % 3] * b + v[(i + 2) % 3] * (1 - a - b);
      rule[p].push_back({x, w * area});
    }
  }
  void init(V *a) {
    std::copy(a, a + 3, v);
    mid = (v[0] + v[1] + v[2]) * (1. / 3);
    n = (v[1] - v[0]).cross(v[2] - v[0]);
    area = n.len() / 2;
    n = n * (.5 / area);
    for (int i = 0; i < 3; i++) {
      V e = v[(i + 1) % 3] - v[i];
      l[i] = e.len();
      h = std::max(h, l[i]);
      u[i] = e * (1 / l[i]);
      out[i] = u[i].cross(n);
    }
    add(0, 2. / 3, 1. / 6, 1. / 3);
    add(1, 1. / 3, 1. / 3, .225, 1);
    add(1, .059715871789770, .470142064105115, .132394152788506);
    add(1, .797426985353087, .101286507323456, .125939180544827);
    add(2, .873821971016996, .063089014491502, .050844906370207);
    add(2, .501426509658179, .249286745170910, .116786275726379);
    add(2, .636502499121399, .310352451033785, .082851075618374);
    add(2, .310352451033785, .636502499121399, .082851075618374);
  }
  // Integral of 1/R, its gradient, and the first moment about the centroid.
  void stat(V x, double &I, V &g, V &m) const {
    V a = v[0] - x, b = v[1] - x, c = v[2] - x;
    double r[] = {a.len(), b.len(), c.len()}, z = -a.dot(n);
    double omega =
        std::abs(z) < 1e-13 * h
            ? 0
            : 2 * atan2(2 * area * z, r[0] * r[1] * r[2] + r[0] * b.dot(c) +
                                          r[1] * a.dot(c) + r[2] * a.dot(b));
    I = -z * omega;
    g = n * (-omega);
    m = {};
    for (int i = 0; i < 3; i++) {
      int j = (i + 1) % 3;
      double d = (v[i] - x).dot(out[i]), s = (v[i] - x).dot(u[i]);
      double L =
          log((r[i] + r[j] + l[i]) / std::max(1.e-30, r[i] + r[j] - l[i]));
      I += d * L;
      g = g - out[i] * L;
      m = m +
          out[i] * (.5 * ((s + l[i]) * r[j] - s * r[i] + (z * z + d * d) * L));
    }
    m = m + (x - mid - n * z) * I;
  }
};
constexpr double k = 6.283185307179586;
template <bool reduced>
void fill_matrix(int nt, V *points, int *idx, double *scale, int ne, int acc,
                 C *T, C *K, C *H, int nr, double alpha) {
  std::vector<Tri> ts(nt);
  for (int i = 0; i < nt; i++)
    ts[i].init(points + 3 * i);
  if (acc == 3)
    for (auto &t : ts)
      t.subdivide();
// Each thread owns a set of testing edges. Duplicate work only on partition
// boundaries.
#pragma omp parallel for schedule(dynamic)
  for (int blk = 0; blk < (nr + 95) / 96; blk++)
    for (int i = 0; i < nt; i++) {
      if (idx[i * 3] / 96 != blk && idx[i * 3 + 1] / 96 != blk &&
          idx[i * 3 + 2] / 96 != blk)
        continue;
      const Tri &a = ts[i];
      for (int j = 0; j < nt; j++) {
        const Tri &b = ts[j];
        double d = (a.mid - b.mid).len() / std::max(a.h, b.h);
        bool near = d < 1.85;
        int p = near ? (acc == 3 ? 4 : 2) : (d < 3 || acc == 3 ? 1 : acc);
        C e[9] = {}, c[9] = {}, f[9] = {};
        for (Q q : a.rule[p]) {
          double ir = 0, ii = 0;
          V gr = {}, gi = {}, mr = {}, mi = {};
          if (near)
            b.stat(q.x, ir, gr, mr);
          for (Q s : b.rule[near ? (acc == 3 ? 3 : 1) : p]) {
            V r = q.x - s.x;
            double h = r.len(), t = k * h, co = cos(t), si = sin(t);
            double u = (co - near) * s.w / h, v = si * s.w / h;
            ir += u;
            ii += v;
            mr = mr + (s.x - b.mid) * u;
            mi = mi + (s.x - b.mid) * v;
            gr = gr - r * ((u + t * v) / (h * h));
            gi = gi + r * ((t * co * s.w / h - v) / (h * h));
          }
          for (int m = 0; m < 3; m++) {
            V y = q.x - a.v[m], w = y.cross(a.n);
            for (int n = 0; n < 3; n++) {
              int z = m * 3 + n;
              V t = b.mid - b.v[n], r = q.x - b.v[n];
              double h = 4 - k * k * y.dot(t);
              e[z] += q.w *
                      C(k * k * y.dot(mi) - h * ii, h * ir - k * k * y.dot(mr));
              if (i != j) {
                V l = r.cross(y), o = r.cross(w);
                c[z] += q.w * C(gr.dot(l), gi.dot(l));
                f[z] += q.w * C(gr.dot(o), gi.dot(o));
              }
            }
          }
        }
        for (int m = 0; m < 3; m++)
          if (idx[i * 3 + m] / 96 == blk && idx[i * 3 + m] < nr)
            for (int n = 0; n < 3; n++) {
              long long z = (long long)idx[i * 3 + m] * ne + idx[j * 3 + n];
              double h = scale[i * 3 + m] * scale[j * 3 + n] / (2 * k);
              if (reduced)
                T[z] +=
                    h * ((1 - alpha) / k * e[3 * m + n] - alpha * f[3 * m + n]);
              else {
                T[z] += e[3 * m + n] * (h / k);
                K[z] += c[3 * m + n] * h;
                H[z] -= f[3 * m + n] * h;
              }
            }
      }
    }
}

extern "C" void assemble(int nt, V *points, int *idx, double *scale, int ne,
                         int acc, C *T, C *K, C *H) {
  fill_matrix<false>(nt, points, idx, scale, ne, acc, T, K, H, ne, 0);
}
extern "C" void partial(int nt, V *points, int *idx, double *scale, int ne,
                        int nr, C *T, double alpha) {
  fill_matrix<true>(nt, points, idx, scale, ne, 0, T, nullptr, nullptr, nr,
                    alpha);
}
