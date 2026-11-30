#include <math.h>
#include <stddef.h>

/* Integrals in a Legendre basis on [-1, 1]. The odd orders retain signed u. */
static inline void spherical(double u, int degree, double *j) {
    if (fabs(u) < 1.5) {
        double leading = 1.0;
        for (int l = 0; l <= degree; ++l) {
            if (l) leading *= u / (2*l+1);
            double term = leading, sum = leading;
            for (int m = 1; m <= 12; ++m) {
                term *= -u*u / (2.0*m*(2*l+2*m+1));
                sum += term;
                if (fabs(term) <= 2e-17*fabs(leading)) break;
            }
            j[l] = sum;
        }
    } else {
        j[0] = sin(u) / u;
        j[1] = (j[0] - cos(u)) / u;
        for (int l = 2; l <= degree; ++l)
            j[l] = ((2*l-1)/u)*j[l-1]-j[l-2];
    }
}

void project_moments(size_t elements, size_t angles, int degree, double k,
                     const double *centers, const double *edges, const double *lengths,
                     const double *dirs, const double *lagrange, double *result) {
    const int width = degree+1;
    for (size_t i = 0; i < elements; ++i) {
        for (size_t a = 0; a < angles; ++a) {
            const double dx=dirs[2*a], dy=dirs[2*a+1];
            const double phase=k*(centers[2*i]*dx+centers[2*i+1]*dy);
            const double u=(0.5*k)*(edges[2*i]*dx+edges[2*i+1]*dy);
            double j[4] = {0};
            spherical(u, degree, j);
            double re0=lengths[i]*cos(phase), im0=lengths[i]*sin(phase);
            for (int node=0;node<width;++node) {
                double re=lagrange[node]*j[0];
                double im=lagrange[width+node]*j[1];
                if (degree>=2) re-=lagrange[2*width+node]*j[2];
                if (degree>=3) im-=lagrange[3*width+node]*j[3];
                size_t idx=2*((i*width+node)*angles+a);
                result[idx]=re0*re-im0*im;
                result[idx+1]=im0*re+re0*im;
            }
        }
    }
}
