// Fourier transform of the outgoing magnetic dipole Green tensor.
// Source angle a, test angle 0. t=(-nz,0,nr), b=(0,1,0) at angle 0.
// Half-circle Gauss-Legendre panels shrink near coincident source/test rings.
#include <complex>
#include <cmath>
using C=std::complex<double>;
extern "C" void rings(double k, double zr,double zi, int M,int N,int P,
                      int G,const double *quad,const double *x,const double *y,C *out){
    C Z(zr,zi);
    for(int i=0;i<N;i++) for(int j=0;j<P;j++){
        auto v=x+4*i, w=y+4*j;
        double r=v[0], R=w[0], dz=v[1]-w[1], rr=v[2], zz=v[3];
        double rho=hypot(r-R,dz)/sqrt(r*R);
        int ij=i*P*4+2*j;
        double l=0;
        while(l<M_PI){
            double h=std::min(M_PI-l, std::min((rho+l)*1.1, 12./(M+k*std::min(r,R))));
            for(int g=0;g<G;g++){
                double a=l+h*quad[2*g], c=cos(a), s=sin(a);
                double X=r-R*c, Y=-R*s, d=sqrt(X*X+Y*Y+dz*dz);
                double u=X/d, b=Y/d, z=dz/d, q=1/(k*d);
                C wave=std::polar((h/M_PI)*quad[2*g+1]/d,k*d);
                C A=wave*C(1-q*q,q), B=wave*C(3*q*q-1,-3*q), H=wave*C(1,q);
                C co[4];
                for(int f=0;f<2;f++){
                    double px=f?-s:-w[3]*c, py=f?c:-w[3]*s, pz=f?0:w[2];
                    C D=B*(u*px+b*py+z*pz);
                    co[f+2]=H*(rr*(u*py-b*px)-zz*(b*pz-z*py))+Z*(A*py+D*b);
                    co[f]=H*(z*px-u*pz)-Z*(A*(rr*pz-zz*px)+D*(rr*z-zz*u));
                }
                double cm=1, sm=0;
                for(int m=0;m<=M;m++){
                    C *o=out+(long)m*N*P*4+ij;
                    o[0]+=cm*co[0]; o[1]+=C(0,sm)*co[1];
                    o[P*2]+=C(0,sm)*co[2]; o[P*2+1]+=cm*co[3];
                    double tmp=cm*c-sm*s; sm=sm*c+cm*s; cm=tmp;
                }
            }
            l+=h;
        }
    }
}
