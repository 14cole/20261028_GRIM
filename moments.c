/* Research only. Double precision radial moments of G and its normal derivative.
   On a Duffy triangle x=u*a, y=u*b, R=u*rho, with Jacobian u.
   Factor out all radial dependence, retaining the angular Gauss integral. */
#include <complex.h>
#include <math.h>
#include <stddef.h>
#include <stdint.h>
#define TERMS 13
typedef double complex Z;
static const double inv=0.159154943091895335768883763372514362;
static const double euler=0.577215664901532860606512090082402431;

/* g[p] integrates u^(p+1) G(u rho), d[p] integrates u^(p+1) * -G'(u rho).
   The directional factor 1/rho and optional sign are applied to d below.
   d accumulates the derivative with the -1/rho factor left outside. */
static inline void integrate(double a,double b,double w, double rho,double proj,
        double length,Z logpart,Z scale,int count,int S,int K,Z *sg,Z *dg) {
    const double s=rho*rho;
    Z L=logpart+inv*log(rho), z=scale*s;
    Z g[3]={0},d[3]={0},c=1.;
    double hm=0.;
    for(int m=0;m<count;m++){
        const int n=2*m;
        const Z f=c*(L-inv*hm);
        const Z q=inv*c;
        for(int p=0;p<3;p++){
            if(S) {
                double v=1./(n+p+2.);
                g[p]+=v*(f-v*q);
            }
            if(K) {
                double v=1./(n+p+1.);
                d[p]+=v*(n*(f-v*q)+q);
            }
        }
        hm+=1./(m+1.);
        c*=z/((m+1.)*(m+1.));
    }
    if(S) {
        const double r=length*w;
        sg[0]+=r*g[0];sg[1]+=r*b*g[1];sg[2]+=r*a*g[1];sg[3]+=r*(a*b)*g[2];
    }
    if(K) {
        const double r=-length*w*proj/s;
        dg[0]+=r*d[0];dg[1]+=r*b*d[1];dg[2]+=r*a*d[1];dg[3]+=r*(a*b)*d[2];
    }
}
static inline void emit(const Z *restrict q,Z *restrict t,int oi,int sj) {
    int r=oi?0:2,c=sj?0:1;
    t[r+c]=q[0]-q[1]-q[2]+q[3];
    t[r+1-c]=q[1]-q[3];
    t[2-r+c]=q[2]-q[3];
    t[3-r-c]=q[3];
}
int radial(int n,int order,const double *u,const double *w,double kr,double ki,
        const double *p0,const double *p1,const double *q0,const double *q1,
        const double *pl,const double *ql,const double *normal,const uint8_t *first,
        const uint8_t *enable,int obs,int S,int K,Z *green,Z *deriv) {
    if(n<0 || order<2 || order>64 || !(kr>0) || !(ki<=0) || !isfinite(kr) || !isfinite(ki))return 1;
    Z k=kr+I*ki;
    Z logpart=inv*(clog(k*.5)+euler)+.25*I, scale=-k*k*.25;
    for(int i=0;i<n;i++)if(enable[i]){
        int o=first[2*i], t=first[2*i+1];
        double x0=(p1[2*i]-p0[2*i])*(o?1.:-1.), y0=(p1[2*i+1]-p0[2*i+1])*(o?1.:-1.);
        double x1=(q1[2*i]-q0[2*i])*(t?1.:-1.), y1=(q1[2*i+1]-q0[2*i+1])*(t?1.:-1.);
        double len=pl[i]*ql[i],kl=hypot(kr,ki)*(pl[i]+ql[i]);
        if(!(len>0.) || !(kl<=1.5))return 1;
        int count=kl<=.125?6:kl<=.5?9:TERMS;
        Z g[4]={0},d[4]={0};
        for(int side=0;side<2;side++){
            for(int j=0;j<order;j++){
                double a=side?u[j]:1.,b=side?1.:u[j];
                double dx=a*x0-b*x1, dy=a*y0-b*y1, rho=sqrt(dx*dx+dy*dy);
                if(!(rho>0.) || !isfinite(rho))return 1;
                double proj=(dx*normal[2*i]+dy*normal[2*i+1])*(obs?-1.:1.);
                integrate(a,b,w[j],rho,proj,len,logpart,scale,count,S,K,g,d);
            }
        }
        if(S)emit(g,green+4*i,o,t);
        if(K)emit(d,deriv+4*i,o,t);
    }
    return 0;
}
