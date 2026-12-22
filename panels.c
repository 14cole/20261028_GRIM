/* G2D-0059 research only. Standard 16-point P1 tensor rule on disjoint pairs. */
#include <math.h>
#include <stdint.h>
#include <complex.h>
typedef double complex Z;
static const double pi2inv=0.159154943091895335768883763372514362;
static const double gamma0=0.577215664901532860606512090082402431;
enum { Q=16, M=12 };
/* Rows of c contain constant and log coefficients of G, then of r dG/dr. */
static inline int finite4(const Z *z){
    for(int a=0;a<4;a++)if(!isfinite(creal(z[a]))||!isfinite(cimag(z[a])))return 0;
    return 1;
}
int panel59(int count, double re, double im, int obs, int sg, int dg,
    const double *t,const double *w,const double *p,const double *u,
    const double *q,const double *v,const double *normal,const double *scale,
    Z *s,Z *d) {
    double k=hypot(re,im);
    if(count<=0||count>65536||!(re>0&&im<=0&&k>=1e-30&&k<=1e30)||
        !(sg||dg)||!t||!w||!p||!q||!u||!v||!normal||!scale||!s||!d)return 1;
    const double f=.25*k*k;
    const Z kdir=(re+I*im)/k, z=-kdir*kdir;
    const Z lead=pi2inv*(gamma0+I*atan2(im,re))+.25*I;
    Z c[M+1][4],a=1;
    double harmonic=0;
    for(int m=0;m<=M;m++){
        if(m){ a*=z/(m*m); harmonic+=1./m; }
        c[m][0]=a*(lead-pi2inv*harmonic);
        c[m][1]=a*(.5*pi2inv);
        c[m][2]=2.*m*c[m][0]+a*pi2inv;
        c[m][3]=2.*m*c[m][1];
    }
    for(int b=0;b<count;b++){
        int l=2*b;
        double xq[Q],yq[Q];
        Z g[4]={0},h[4]={0};
        for(int j=0;j<Q;j++){
            xq[j]=q[l]+t[j]*v[l];
            yq[j]=q[l+1]+t[j]*v[l+1];
        }
        for(int i=0;i<Q;i++){
            double xp=p[l]+t[i]*u[l],yp=p[l+1]+t[i]*u[l+1];
            Z gx=0,gy=0,hx=0,hy=0;
            for(int j=0;j<Q;j++){
                double dx=xp-xq[j],dy=yp-yq[j],r2=dx*dx+dy*dy,x=f*r2;
                if(!(r2>1.e-24&&x>2.5e-25&&x<=1.))return 2;
                double lx=log(x);
                Z a0=c[M][0],a1=c[M][1],b0=c[M][2],b1=c[M][3];
                for(int m=M-1;m>=0;m--){
                    a0=x*a0+c[m][0];a1=x*a1+c[m][1];
                    b0=x*b0+c[m][2];b1=x*b1+c[m][3];
                }
                double l0=w[j]*(1.-t[j]),l1=w[j]*t[j];
                if(sg){Z green=a0+lx*a1;gx+=l0*green;gy+=l1*green;}
                if(dg){
                    double proj=(dx*normal[l]+dy*normal[l+1])/r2;
                    Z dz=(b0+lx*b1)*(obs?proj:-proj);hx+=l0*dz;hy+=l1*dz;
                }
            }
            double r0=w[i]*(1.-t[i]),r1=w[i]*t[i];
            g[0]+=gx*r0;g[1]+=gy*r0;g[2]+=gx*r1;g[3]+=gy*r1;
            h[0]+=hx*r0;h[1]+=hy*r0;h[2]+=hx*r1;h[3]+=hy*r1;
        }
        for(int j=0;j<4;j++){s[4*b+j]=g[j]*scale[b];d[4*b+j]=h[j]*scale[b];}
        if(!finite4(s+4*b)||!finite4(d+4*b))return 3;
    }
    return 0;
}
