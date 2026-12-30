// Body of revolution MFIE. Output is I/2 minus K (unit free-space impedance).
#include <cmath>
#include <complex>
#include <algorithm>
#include <vector>
using C=std::complex<double>;
constexpr double pi=3.14159265358979323846;
constexpr int MAXM=52, MAXP=12;
struct Panel {double r,z,v,c,h;}; // angle from +z, signed curvature, length
struct Point {double r,z,a,b;};
static Point at(Panel p,double t) {
    double w=p.c*t/2, l=(w==0?t:2*sin(w)/p.c);
    return {p.r+l*sin(p.v+w),p.z+l*cos(p.v+w),sin(p.v+2*w),cos(p.v+2*w)};
}
struct Rule {int n;const double *x,*w;};
struct Kernel {
    double k; int M,F;
    Rule q;
    double table[160][MAXM],u[160];
    void init(){
        for(int i=0;i<F;i++){
            double v=pi*(i+.5)/F;
            u[i]=2*pow(sin(v/2),2);
            for(int m=0;m<=M+1;m++)table[i][m]=cos(m*v);
        }
    }
    // Fourier moments of radial derivative divided by R, with sign reversed.
    // Fold the angular integral onto [0,pi]. Interpolate in the meridian only.
    void moments(double d2,double rr,C *G,C *H,C *S){
        double gr[MAXM]={},gi[MAXM]={},hr[MAXM]={},hi[MAXM]={};
        if(d2>rr*.42){
            for(int i=0;i<F;i++){
                double a=d2+2*rr*u[i],R=sqrt(a),v=k*R,c=cos(v),s=sin(v);
                double w=.5/(F*a*R),re=w*(c+v*s),im=w*(v*c-s);
                for(int m=0;m<=M+1;m++){
                    gr[m]+=table[i][m]*re;gi[m]+=table[i][m]*im;
                }
            }
            for(int m=0;m<=M+1;m++)G[m]={gr[m],gi[m]};
            for(int m=0;m<=M;m++){
                H[m]=G[m]-.5*(G[abs(m-1)]+G[m+1]);
                S[m]=C(0,.5)*(G[abs(m-1)]-G[m+1]);
            }
        }else{
            double scale=sqrt(d2/rr);
            for(double l=0,r;l<pi;l=r){
                r=std::min(pi,l+std::min(.265,std::max(l,scale)));
                for(int i=0;i<q.n;i++){
                    double v=l+(r-l)*q.x[i],sn=sin(v/2),h=2*sn*sn;
                    double a=d2+2*rr*h,R=sqrt(a),p=k*R,c=cos(p),s=sin(p);
                    double w=(r-l)*q.w[i]/(2*pi*a*R),re=w*(c+p*s),im=w*(p*c-s);
                    double y=1.,dy=-h;
                    for(int m=0;m<=M;m++){
                        gr[m]+=y*re;gi[m]+=y*im;hr[m]+=h*y*re;hi[m]+=h*y*im;
                        y+=dy;dy-=2*h*y;
                    }
                }
            }
            // sin(phi)sin(m phi)=(1-cos(phi))*(1+2*cos(phi)+...+cos(m phi)).
            C sum=0.;
            for(int m=0;m<=M;m++){
                G[m]={gr[m],gi[m]};H[m]={hr[m],hi[m]};
                S[m]=m?C(0,1)*(sum+H[m]):0.;
                sum+=(m?2.:1.)*H[m];
            }
        }
    }
    void ring(Point t,Point s,double w,C *a,bool flat){
        double dr=t.r-s.r,dz=t.z-s.z, d2=dr*dr+dz*dz;
        C G[MAXM],H[MAXM],S[MAXM];
        moments(d2,t.r*s.r,G,H,S);
        double q=dz*s.a+s.r*s.b, L=flat?0.:dz*s.a-dr*s.b,U=flat?0.:t.a*dz-t.b*dr;
        for(int m=0;m<=M;m++){
            a[m]=w*(L*G[m]-q*H[m]);
            a[(M+1)+m]=(-w*dz)*S[m];
            a[2*(M+1)+m]=w*(t.a*q-t.r*t.b*s.a)*S[m];
            a[3*(M+1)+m]=w*(U*G[m]+(t.b*t.r-t.a*dz)*H[m]);
        }
    }
};
extern "C" int assemble(double k,int M,int F,int np,const Panel *p,int P,const double *gl,
                         int Q,const double *fine,int A,const double *theta,C *out){
    if(P>MAXP||M+2>MAXM||F>160||F<1)return -1;
    Kernel K;K.k=k;K.M=M;K.F=F;K.q={A,theta,theta+A};K.init();
    int N=np*P,B=4*(M+1);
    double iw[MAXP];
    for(int j=0;j<P;j++){
        iw[j]=1.;
        for(int h=0;h<P;h++)if(h!=j)iw[j]/=(gl[j]-gl[h]);
    }
    for(int i=0;i<N;i++){
        int row=i/P;
        Point t=at(p[row],p[row].h*gl[i%P]);
        C a[4*MAXM];
        for(int col=0;col<np;col++){
            Panel b=p[col];
            C *block=out+((long)i*N+col*P)*B;
            bool flat=row==col&&b.c==0;
            Point mid=at(b,.5*b.h);
            if(row!=col&&hypot(t.r-mid.r,t.z-mid.z)>1.7*b.h){
                for(int j=0;j<P;j++){
                    Point s=at(b,b.h*gl[j]);
                    K.ring(t,s,b.h*gl[j+P]*s.r,block+j*B,false);
                }
                continue;
            }
            std::fill(block,block+P*B,C(0));
            auto sample=[&](double x,double weight){
                Point s=at(b,b.h*x);
                K.ring(t,s,b.h*weight*s.r,a,flat);
                for(int j=0;j<P;j++){
                    double v=iw[j];
                    for(int h=0;h<P;h++)if(h!=j)v*=x-gl[h];
                    for(int h=0;h<B;h++)block[j*B+h]+=v*a[h];
                }
            };
            if(row==col){
                double x=gl[i%P];
                for(int j=0;j<Q;j++){
                    double u=fine[j],w=3*u*u*fine[Q+j],v=u*u*u;
                    sample(x-x*v,w*x);sample(x+(1-x)*v,w*(1-x));
                }
            }else{
                Point s0=at(b,0),s1=at(b,b.h);
                double d0=hypot(t.r-s0.r,t.z-s0.z),d1=hypot(t.r-s1.r,t.z-s1.z);
                double h=std::min(d0,d1)/b.h;
                for(double l=0,r;l<1;l=r){
                    r=std::min(1.,l+std::max(l,h));
                    for(int j=0;j<Q;j++){
                        double x=l+(r-l)*fine[j];
                        sample(d0<d1?x:1-x,(r-l)*fine[Q+j]);
                    }
                }
            }
        }
        C *diag=out+((long)i*N+i)*B;
        for(int m=0;m<=M;m++){diag[m]+=.5;diag[3*(M+1)+m]+=.5;}
    }
    return 0;
}
