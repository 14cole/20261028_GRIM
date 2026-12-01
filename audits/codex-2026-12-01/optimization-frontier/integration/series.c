#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include "coeff.h"

static inline void series(double q, int n, double *j0, double *q0, double *dj0, double *dq0) {
    double a=A[n], b=B[n], da=n*A[n], db=n*B[n];
    for (int m=n-1;m>=1;--m) {
        a=a*q+A[m]; b=b*q+B[m];
        da=da*q+m*A[m]; db=db*q+m*B[m];
    }
    *j0=a*q+1; *q0=b*q; *dj0=da; *dq0=db;
}
int short_kernel(size_t count, const double *r, double k, int derivative, double *green, double *dout) {
    for(size_t i=0;i<count;i++) {
        double z=k*r[i];
        if (!(z>0 && z<=4)) return 1;
        double q=-.25*z*z, j, hs, dj, dh;
        if(z<=.25) series(q,6,&j,&hs,&dj,&dh);
        else if(z<=1.) series(q,10,&j,&hs,&dj,&dh);
        else series(q,17,&j,&hs,&dj,&dh);
        double lg=log(z)-0.11593151565841244881; /* Euler gamma - log(2) */
        green[2*i]=0.15915494309189533577*(lg*j-hs);
        green[2*i+1]=.25*j;
        if(derivative) {
            double j1=z*.5*dj;
            dout[2*i]=k*0.15915494309189533577*(lg*j1-j/z-.5*z*dh);
            dout[2*i+1]=.25*k*j1;
        }
    }
    return 0;
}
