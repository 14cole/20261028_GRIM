/* GHOST research. Adaptive P1 panel pairs with two independent subintervals.
   Use the original segment for both trial functions and all physical offsets.
   Direct series is restricted to |kr| <= 2. Outside, ask for the original rule. */
#include <math.h>
#include <complex.h>
typedef double complex Z;
enum {MAXQ=64, M=12};
int interval72(int a,int b,int obs,int sg,int dg,const double *g,
               const double *t,const double *w,const double *v,const double *h,Z *result) {
    if (!g||!result||!t||!w||!v||!h||a<2||a>MAXQ||b<2||b>MAXQ||!(sg||dg))return 1;
    const double re=g[0], im=g[1], k=hypot(re,im);
    const double oa=g[2],u=g[3]-oa,sa=g[4],z=g[5]-sa, length=(g[6]*u)*(g[7]*z);
    if(!(re>0&&im<=0&&k>=1e-30&&k<=1e30&&oa>=0&&sa>=0&&g[3]<=1&&g[5]<=1&&u>0&&z>0&&length>0))return 1;
    const double f=.25*k*k, s=.159154943091895335768883763372514362;
    const Z kd=(re+I*im)/k, base=-kd*kd, lead=s*(.577215664901532860606512090082402431+I*atan2(im,re))+.25*I;
    Z c[M+1][4],p=1;
    double harmonic=0, X[MAXQ],Y[MAXQ],L[MAXQ],R[MAXQ];
    for(int m=0;m<=M;m++){
        if(m){p*=base/(m*m);harmonic+=1./m;}
        c[m][0]=p*(lead-s*harmonic);
        c[m][1]=p*(.5*s);
        c[m][2]=2.*m*c[m][0]+p*s;
        c[m][3]=2.*m*c[m][1];
    }
    for(int j=0;j<b;j++){
        double r=sa+z*v[j];
        X[j]=g[12]+r*g[14]; Y[j]=g[13]+r*g[15];
        L[j]=h[j]*(1.-r);R[j]=h[j]*r;
    }
    Z out[8]={0};
    for(int i=0;i<a;i++){
        const double q=oa+u*t[i],xo=g[8]+q*g[10],yo=g[9]+q*g[11];
        Z S=0,T=0,K=0,J=0;
        for(int j=0;j<b;j++){
            const double dx=xo-X[j],dy=yo-Y[j],r2=dx*dx+dy*dy,x=f*r2;
            if(!(r2>1.e-24&&x>2.5e-25&&x<=1.))return 2;
            const double lx=log(x);
            Z A=c[M][0],B=c[M][1],U=c[M][2],V=c[M][3];
            for(int m=M-1;m>=0;m--){
                A=A*x+c[m][0];B=B*x+c[m][1];U=U*x+c[m][2];V=V*x+c[m][3];
            }
            if(sg){Z val=A+lx*B;S+=L[j]*val;T+=R[j]*val;}
            if(dg){
                double proj=(dx*g[16]+dy*g[17])/r2;
                Z val=(U+lx*V)*(obs?proj:-proj);
                K+=L[j]*val; J+=R[j]*val;
            }
        }
        double left=w[i]*(1.-q),right=w[i]*q;
        out[0]+=left*S;out[1]+=left*T;out[2]+=right*S;out[3]+=right*T;
        out[4]+=left*K;out[5]+=left*J;out[6]+=right*K;out[7]+=right*J;
    }
    for(int i=0;i<8;i++){
        result[i]=length*out[i];
        if(!isfinite(creal(result[i]))||!isfinite(cimag(result[i])))return 3;
    }
    return 0;
}
