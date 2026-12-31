// Independent integration of local RWG pairs by changes of domain.
// Integrate the full outgoing kernel, without analytic Laplace subtraction.
#include <algorithm>
#include <cmath>
#include <complex>
#include <cstddef>
using C=std::complex<double>;
struct P {
    double x,y,z;
    P operator+(P q) const {return {x+q.x,y+q.y,z+q.z};}
    P operator-(P q) const {return {x-q.x,y-q.y,z-q.z};}
    P operator*(double a) const {return {x*a,y*a,z*a};}
};
inline double dot(P a,P b) { return a.x*b.x+a.y*b.y+a.z*b.z; }

struct Accumulate {
    P const *a,*b;
    double k;
    C *out;
    void add(P x,P y,double weight,double covariance=0.) {
        P d=x-y;
        double r=std::sqrt(dot(d,d));
        double scale=weight/(4*3.14159265358979323846*r);
        C integrand={scale*std::cos(k*r),-scale*std::sin(k*r)};
        for(int u=0;u<3;++u) for(int v=0;v<3;++v){
            double f=(dot(x-a[u],y-b[v])+covariance)*.25-1./(k*k);
            out[3*u+v]+=integrand*f;
        }
    }
};

// Reorder triangles once in Python. Arrays of barycentric nodes x and
// weights w cover the unit interval, with ordinary (unscaled) measure.
extern "C" void pairblock(const P *a,const P *b,int common,double k,
                           const double *x,const double *w,int n,C *out) {
    Accumulate sum{a,b,k,out};
    if(common==3){
        // Partition the difference simplex by the signs of its coordinates.
        // Integrate over its translated, scaled triangle of intersections.
        P center=(a[0]+a[1]+a[2])*(1./3.);
        double variance=0.;
        for(int u=0;u<3;u++) variance+=dot(a[u]-center,a[u]-center)/12.;
        for(int side=0;side<3;side++) for(int i=0;i<n;i++) for(int j=0;j<n;j++){
            double r=x[i],s=x[j],t=1-r;
            P alpha=center*t+a[side]*r;
            P beta=center*t+(a[(side+1)%3]*s+a[(side+2)%3]*(1-s))*r;
            double weight=2*r*t*t*w[i]*w[j];
            sum.add(alpha,beta,weight,t*t*variance);
            sum.add(beta,alpha,weight,t*t*variance);
        }
    } else if(common==2){
        // Project both integration parameters onto the common reference
        // edge. Integrate the free translation along the edge exactly.
        P edge=a[1]-a[0];
        for(int i=0;i<n;i++) for(int j=0;j<n;j++) for(int s=0;s<n;s++){
            double r=x[i],t=x[s],left=1-r;
            P m=a[0]+edge*(left/2);
            double variance=left*left*dot(edge,edge)/12.;
            for(int large=0;large<2;large++){
                double u=large?r:r*x[j],v=large?r*x[j]:r;
                P d=edge*(u*t);
                double weight=4*u*r*left*w[i]*w[j]*w[s];
                sum.add(m+d+(a[2]-a[0])*(u*(1-t)),m+(b[2]-a[0])*v,weight,variance);
                sum.add(m+(a[2]-a[0])*v,m+d+(b[2]-a[0])*(u*(1-t)),weight,variance);
            }
        }
    } else {
        for(int i=0;i<n;i++) for(int j=0;j<n;j++){
            P p=(a[1]-a[0])*x[i]+(a[2]-a[0])*(1-x[i]);
            P q=(b[1]-b[0])*x[j]+(b[2]-b[0])*(1-x[j]);
            for(int s=0;s<n;s++) for(int t=0;t<n;t++){
                double u=x[s],v=x[t],base=4*w[i]*w[j]*w[s]*w[t];
                if(common==1){
                    // Two sectors of the radial square.
                    double weight=base*u*u*u*v;
                    sum.add(a[0]+p*u,b[0]+q*(u*v),weight);
                    sum.add(a[0]+p*(u*v),b[0]+q*u,weight);
                } else {
                    sum.add(a[0]+p*u,b[0]+q*v,base*u*v);
                }
            }
        }
    }
}
