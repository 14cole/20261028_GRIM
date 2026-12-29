// PEC magnetic-field operator. Unit flux RWG. Time convention exp(+i omega t).
#include <cmath>
#include <algorithm>
#include <complex>
using C=std::complex<double>;
struct V{
 double x,y,z;
 V operator+(V a)const{return {x+a.x,y+a.y,z+a.z};}
 V operator-(V a)const{return {x-a.x,y-a.y,z-a.z};}
 V operator*(double s)const{return {x*s,y*s,z*s};}
};
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
double norm(V v){return sqrt(dot(v,v));}
struct Panel{
 V p[3],center,normal,t[3],out[3];double area,rad,len[3];
 void init(const V *v){
  center=(v[0]+v[1]+v[2])*(1./3);
  normal=cross(v[1]-v[0],v[2]-v[0]);
  area=norm(normal)/2;normal=normal*(.5/area);rad=0;
  for(int j=0;j<3;j++){
   p[j]=v[j];V a=v[(j+1)%3]-p[j];len[j]=norm(a);t[j]=a*(1./len[j]);
   out[j]=cross(t[j],normal);rad=std::max(rad,norm(p[j]-center));}
 }
};
struct Quad{double a,b,c,w;V at(const Panel&P)const{return P.p[0]*a+P.p[1]*b+P.p[2]*c;}};
V integral_gradient(const V &x,const Panel&B){
 V u[3]={B.p[0]-x,B.p[1]-x,B.p[2]-x};
 double r[3]={norm(u[0]),norm(u[1]),norm(u[2])};
 double h=dot(B.normal,u[0]);
 double den=r[0]*r[1]*r[2]+dot(u[0],u[1])*r[2]+dot(u[1],u[2])*r[0]+dot(u[2],u[0])*r[1];
 V g=B.normal*(2*atan2(2*B.area*h,den));
 for(int i=0;i<3;i++){
  double L=log1p(2*B.len[i]/std::max(r[i]+r[(i+1)%3]-B.len[i],1e-300));
  g=g-B.out[i]*L;
 }
 return g*(1/B.area);
}
// -n x [grad G x (y-b)] = (x-b)(n.grad G) - grad G (n.(x-b)).
inline void contract(C (&z)[3][3],const V &x,const Panel&A,const Panel&B,
                     V gr,V gi,double w){
 double nr=dot(gr,A.normal),ni=dot(gi,A.normal);
 for(int i=0;i<3;i++){
  V a=x-A.p[i];double pr=dot(gr,a),pi=dot(gi,a);
  for(int j=0;j<3;j++){
   V b=x-B.p[j];double d=dot(a,b),h=dot(A.normal,b);
   z[i][j]+=C(d*nr-h*pr,d*ni-h*pi)*w;
  }
 }
}
extern "C" void magnetic(const V*p,int nt,int ne,const int*edges,const Quad*far,int nf,const Quad*near,int ng,const Quad*hi,int nh,double k,C*Z,const int*perm,int cnt){
 Panel *pan=new Panel[nt];for(int i=0;i<nt;i++)pan[i].init(p+3*i);
 for(int i=0;i<nt;i++){
  bool rep=false;for(int a=0;a<3;a++)rep|=abs(perm[abs(edges[i*3+a])-1])<=cnt;
  if(!rep)continue;
  const Panel&A=pan[i];
  for(int j=0;j<nt;j++){
   const Panel&B=pan[j];
   C z[3][3]={};
   if(i==j){
    // One half of the mass matrix. Principal value on the same flat face vanishes.
    for(int a=0;a<3;a++)for(int b=0;b<3;b++){
     for(int s=0;s<nf;s++){
      V x=far[s].at(A);z[a][b]+=far[s].w*dot(x-A.p[a],x-A.p[b])/(8*A.area);
     }
    }
   }else{
    double ratio=norm(A.center-B.center)/(A.rad+B.rad);
    bool sub=ratio<1.15, close=ratio<2.6;
    if(std::abs(dot(A.normal,B.normal))>1.-1.e-13 && std::abs(dot(A.normal,B.center-A.center))<A.rad*1.e-10)continue;
    const Quad*q=close?near:far;int ns=close?ng:nf;
    if(sub)for(int s=0;s<nh;s++){
     V x=hi[s].at(A);
     contract(z,x,A,B,integral_gradient(x,B),{0,0,0},hi[s].w/(16*M_PI));
    }
    for(int s=0;s<ns;s++){
     V x=q[s].at(A),gr={0,0,0},gi={0,0,0};
     for(int u=0;u<ns;u++){
      V h=q[u].at(B)-x;double r=norm(h),t=k*r;
      double a=cos(t),b=sin(t),w=q[u].w/(r*r*r);
      gr=gr+h*((a+t*b-double(sub))*w);
      gi=gi+h*((t*a-b)*w);
     }
     contract(z,x,A,B,gr,gi,q[s].w/(16*M_PI));
    }
   }
   for(int a=0;a<3;a++)for(int b=0;b<3;b++){
    int x=edges[3*i+a],y=edges[3*j+b],u=perm[abs(x)-1],v=perm[abs(y)-1];
    if(abs(u)>cnt)continue;
    bool positive=((x>0)==(u>0))==((y>0)==(v>0));
    Z[long(abs(u)-1)*ne+abs(v)-1]+=positive?z[a][b]:-z[a][b];
   }
  }
 }
 delete[]pan;
}
