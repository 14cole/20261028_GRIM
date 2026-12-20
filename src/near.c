/* Standalone research shim. Only real geometry and real-valued weights.
   No Bessel tables, floors, basis changes, coefficient sums or threading. */
#include <stdint.h>
#include <math.h>
typedef int64_t count;
void nodes(count m, count q, const double *frame, const double *x, const double *y,
           double *restrict dist, double *restrict projection, double *restrict basis) {
    for(count i=0;i<m;i++) {
        const double *a=frame+10*i;
        for(count j=0;j<q;j++) {
            const double dx=(a[0]+x[j]*a[2])-y[j]*a[4];
            const double dy=(a[1]+x[j]*a[3])-y[j]*a[5];
            const double r=sqrt(dx*dx+dy*dy);
            const double u=a[8]?x[j]:1.0-x[j];
            count k=i*q+j;
            dist[k]=r;
            projection[k]=r!=0.0?(dx*a[6]+dy*a[7])/r:0.0;
            basis[2*k]=1.0-u;
            basis[2*k+1]=u;
        }
    }
}
void weight(count m,count q,const double *frame,const double *y,const double *w,
            const double *projection,const double *values, int mode, double *restrict out) {
    for(count i=0;i<m;i++) {
        const int direct=frame[10*i+9]!=0.;
        for(count j=0;j<q;j++) {
            count k=i*q+j;
            double u=direct?y[j]:1.0-y[j];
            double re=values[k*2], im=values[k*2+1];
            if(mode) {
                re*=projection[k]; im*=projection[k];
                if(mode<0) { re=-re; im=-im; }
            }
            re*=w[j]; im*=w[j];
            out[4*k]=re*(1.-u); out[4*k+1]=im*(1.-u);
            out[4*k+2]=re*u; out[4*k+3]=im*u;
        }
    }
}
void fixed(count m,count q,const double *o,const double *s,const double *n,
           double *restrict dist,double *restrict dot) {
    for(count i=0;i<m;i++) for(count a=0;a<q;a++) for(count b=0;b<q;b++) {
        count k=(i*q+a)*q+b;
        double x=o[2*(i*q+a)]-s[2*(i*q+b)], y=o[2*(i*q+a)+1]-s[2*(i*q+b)+1];
        dist[k]=sqrt(x*x+y*y);
        dot[k]=x*n[2*i]+y*n[2*i+1];
    }
}
