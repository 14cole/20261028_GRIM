// Independent facet MFIE. All points and frames are Cartesian.
// The unit normal is t[0] cross t[1]. The azimuthal side can collapse at a pole.
#include <cmath>
#include <complex>
#include <algorithm>
using C=std::complex<double>;
struct V {
    double x,y,z;
    V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
    V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
    V operator*(double a)const{return {x*a,y*a,z*a};}
    double dot(V a)const{return x*a.x+y*a.y+z*a.z;}
    double sq()const{return dot(*this);}
};
struct Face {
    V mid,t[2],n;
    double w0,w1,length;
    V map(double x,double y)const{
        return mid+t[0]*((x-.5)*(w0+y*(w1-w0)))+t[1]*(length*(y-.5));
    }
};
struct Gauss {const double *x,*w;int n;};
struct Integrate {
    const Face &a,&b;
    const double *co;
    double k;
    int na,nb;
    Gauss g,q;
    // Moments of -grad G, resolved into target tangents and normal.
    C z[9][3]={};
    void patch(double x,double y,double h,double l,int depth){
        V d=a.mid-b.map(x+.5*h,y+.5*l);
        double w=h*std::max(b.w0+y*(b.w1-b.w0),b.w0+(y+l)*(b.w1-b.w0));
        double p=l*b.length;
        double diam=w*w+p*p+.25*l*l*(b.w1-b.w0)*(b.w1-b.w0);
        if(depth<24&&d.sq()<.85*diam){
            if(w>p){
                patch(x,y,.5*h,l,depth+1);
                patch(x+.5*h,y,.5*h,l,depth+1);
            }else{
                patch(x,y,h,.5*l,depth+1);
                patch(x,y+.5*l,h,.5*l,depth+1);
            }
            return;
        }
        auto r=depth||d.sq()<7*diam?q:g;
        for(int j=0;j<r.n;j++){
            double v=y+l*r.x[j],width=b.w0+v*(b.w1-b.w0);
            double ww=width*h*l*b.length*r.w[j]/(4*3.14159265358979323846);
            double pv[3]={1,0,0};
            if(nb>1)for(int s=0;s<3;s++)pv[s]=co[3*s]+v*(co[3*s+1]+v*co[3*s+2]);
            V delta=a.mid-b.map(.5,v);
            for(int i=0;i<r.n;i++){
                double u=x+h*r.x[i]-.5;
                V D=delta-b.t[0]*(u*width);
                double t=D.sq(),R=sqrt(t),arg=k*R;
                double wgt=ww*r.w[i]/(R*t),sn=sin(arg),cs=cos(arg);
                C G(wgt*(cs+arg*sn),wgt*(arg*cs-sn));
                C grad[3]={G*D.dot(a.t[0]),G*D.dot(a.t[1]),G*D.dot(a.n)};
                double pu[3]={.5*u*(u-1),1-u*u,.5*u*(u+1)};
                if(na==1)pu[0]=1;
                for(int s=0;s<nb;s++)for(int e=0;e<na;e++)
                    for(int k1=0;k1<3;k1++)z[na*s+e][k1]+=grad[k1]*(pu[e]*pv[s]);
            }
        }
    }
};
extern "C" void rows(int M,int L,int lo,int hi,const Face *f,const double *c,
                     const int *pos,int na,int nb,double k,int n,const double *g,
                     int m,const double *q,C *A){
    for(int i=lo;i<hi;i++){
        auto &a=f[i];
        C *row=A+4L*(i-lo)*M*L;
        for(int j=0;j<M;j++)for(int v=0;v<L;v++){
            auto &b=f[j*L+v];
            if(!j&&i==v)continue; // planar self PV is exactly zero
            if(a.n.z==-1. && b.n.z==-1. && a.mid.z==b.mid.z)continue;
            Integrate K{a,b,c+9*v,k,na,nb,{g,g+n,n},{q,q+m,m}};
            K.patch(0.,0.,1.,1.,0);
            for(int s=0;s<nb;s++)for(int e=0;e<na;e++){
                int az=(j+M+e-na/2)%M;
                C *target=row+4*(az*L+pos[3*v+s]);
                C *D=K.z[s*na+e];
                for(int u=0;u<2;u++)for(int w=0;w<2;w++)
                    target[2*u+w]+=D[u]*a.n.dot(b.t[w])-D[2]*a.t[u].dot(b.t[w]);
            }
        }
        row[4*i]+=.5;
        row[4*i+3]+=.5;
    }
}
