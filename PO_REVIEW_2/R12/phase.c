/* Arithmetic equivalent of GRIM's triangular phase average. No C99 complex ABI. */
#include <math.h>
#include <stddef.h>
#ifdef _WIN32
#define API __declspec(dllexport)
#else
#define API
#endif

static void ramp(double v,double *a,double *b) {
    double h=v*0.5;
    double s=(h==0.0)?1.0:sin(h)/h;
    *a=cos(h)*s;
    *b=sin(h)*s;
}

API void phase(size_t n,const double *a,const double *b,const double *c,double *out) {
    for (size_t i=0;i<n;++i) {
        double p=a[i], x=b[i]-p, y=c[i]-p;
        if (fabs(y)<fmax(fabs(x-y),fabs(x))) {
            p=b[i];
            if (fabs(x-y)>=fabs(x)) { x=a[i]-p; y=c[i]-p; }
            else { x=c[i]-p; y=a[i]-p; }
        }
        double re,im;
        if (fabs(y)<1.e-3) {
            re=.5-(x*x+x*y+y*y)/24.0;
            im=(x+y)/6.;
        } else {
            double u,v,s,t;
            ramp(x-y,&u,&v);
            ramp(x,&s,&t);
            re=(sin(y)*u+cos(y)*v-t)/y;
            im=(s-cos(y)*u+sin(y)*v)/y;
        }
        out[2*i]=2*(cos(p)*re-sin(p)*im);
        out[2*i+1]=2*(sin(p)*re+cos(p)*im);
    }
}
