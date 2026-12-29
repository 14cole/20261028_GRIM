#include <math.h>
#include <complex.h>
static inline double complex ramp(double x){
 double h=x/2;return h==0?1:cexp(I*h)*(sin(h)/h);
}
void phase(long n,double *a,double *b,double *c,double complex *out){
 for(long i=0;i<n;i++){
  double p=a[i],x=b[i]-p,y=c[i]-p;
  if(fabs(y)<fmax(fabs(x-y),fabs(x))){
   p=b[i];
   if(fabs(x-y)>=fabs(x)){x=a[i]-p;y=c[i]-p;}
   else{x=c[i]-p;y=a[i]-p;}
  }
  double complex v=fabs(y)<1e-3 ? .5+I*(x+y)/6-(x*x+x*y+y*y)/24 :
   (cexp(I*y)*ramp(x-y)-ramp(x))/(I*y);
  out[i]=2*cexp(I*p)*v;
 }
}
