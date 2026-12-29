// PEC electric-field integral equation, linear edge (RWG) functions.
// Omits edge-length normalization and the common factor 1/(4 pi).
// Triangle points are centered only in moment contractions, gradients are in m.
#include <vector>
#include <cmath>
#include <algorithm>
#include <complex>
using namespace std;
using C=complex<double>;
struct V { double x,y,z;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(double a)const{return {x*a,y*a,z*a};}
};
inline double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
inline V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
inline double length(V a){return sqrt(dot(a,a));}
struct Pt{V p; double w;};
using Rule=vector<Pt>;
void quad(Rule& out,V a,V b,V c,int level,int degree,double wt=1){
 if(level>0){
  V d=(a+b)*.5,e=(b+c)*.5,f=(c+a)*.5;
  quad(out,a,d,f,level-1,degree,wt*.25);quad(out,d,b,e,level-1,degree,wt*.25);
  quad(out,f,e,c,level-1,degree,wt*.25);quad(out,d,e,f,level-1,degree,wt*.25);return;
 }
 auto put=[&](double t,double w){
   double r=1-2*t;
   out.push_back({a*r+(b+c)*t,w*wt});out.push_back({b*r+(a+c)*t,w*wt});out.push_back({c*r+(a+b)*t,w*wt});
 };
 if(degree==2)put(1./6,1./3);
 else if(degree==4){put(.445948490915965,.223381589678011);put(.091576213509771,.109951743655322);}
 else{
  out.push_back({(a+b+c)*(1./3),.225*wt});
  put(.470142064105115,.132394152788506);put(.101286507323456,.125939180544827);
 }
}
struct Face {
 V v[3],n,u[3],t[3],center; double area,radius=0;
 Rule far,near,regular,test,adj;
 Face(const V *p,int qual){
  for(int i=0;i<3;i++)v[i]=p[i];
  center=(v[0]+v[1]+v[2])*(1./3);
  n=cross(v[1]-v[0],v[2]-v[0]);area=.5*length(n);n=n*(.5/area);
  for(int i=0;i<3;i++){
   V l=v[(i+1)%3]-v[i];t[i]=l*(1/length(l));u[i]=cross(t[i],n);
   radius=max(radius,length(v[i]-center));
  }
  quad(far,v[0],v[1],v[2],0,qual==2?5:4);
  quad(near,v[0],v[1],v[2],qual==2?1:0,5);
  quad(regular,v[0],v[1],v[2],qual>=1?1:0,5);
  quad(test,v[0],v[1],v[2],qual+1,5);
  quad(adj,v[0],v[1],v[2],qual,5);
 }
};
struct M {
 double g=0,ab=0;V a={},b={};
 void add(double val,V x,V y){
  g+=val;a=a+x*val;b=b+y*val;ab+=val*dot(x,y);
 }
 double at(V x,V y,double ki)const{return .25*(ab+dot(x,b)+dot(y,a)+dot(x,y)*g)-g*ki;}
};
// Average over b of 1/R and (y-b.center)/R at a fixed x.
// Surface divergence theorem reduces the integrals to three edges and a solid angle.
void stat(M& m,const Face& a,const Face& b,const Rule& rule,bool reverse){
 for(auto &pt:rule){
  V x=pt.p,r[3];double l[3];
  for(int i=0;i<3;i++){r[i]=b.v[i]-x;l[i]=length(r[i]);}
  double h=dot(r[0],b.n);
  V q=x+b.n*h;
  double s=0;V f={};
  for(int i=0;i<3;i++){
   int j=(i+1)%3;double d=dot(r[i],b.u[i]),t0=dot(r[i],b.t[i]),t1=dot(r[j],b.t[i]);
   double L=t1-t0;
   double w=log((l[i]+l[j]+L)/max(1e-28,l[i]+l[j]-L));
   s+=d*w;
   f=f+b.u[i]*(.5*(t1*l[j]-t0*l[i]+(d*d+h*h)*w));
  }
  if(abs(h)>1e-15){
   double den=l[0]*l[1]*l[2]+dot(r[0],r[1])*l[2]+dot(r[1],r[2])*l[0]+dot(r[2],r[0])*l[1];
   s-=abs(h)*2*atan2(abs(2*b.area*h),den);
  }
  double scale=.5*pt.w/b.area;
  V da=x-a.center,db=(q-b.center)*s+f;
  m.g+=scale*s;m.ab+=scale*dot(da,db);
  if(!reverse){m.a=m.a+da*(scale*s);m.b=m.b+db*scale;}
  else {m.b=m.b+da*(scale*s);m.a=m.a+db*scale;}
 }
}
void pairM(const Face&a,const Face&b,double k,int qual,M& re,M& im){
 double dist=length(a.center-b.center),ratio=dist/(a.radius+b.radius);
 bool local=ratio<1.6;
 bool touch=false;
 if(local){
  for(V v:a.v)for(V u:b.v)if(length(v-u)<1e-13)touch=true;
  stat(re,a,b,touch?a.test:a.adj,false);
  stat(re,b,a,touch?b.test:b.adj,true);
 }
 const Rule& ra=touch?a.regular:(ratio<2?a.near:a.far);
 const Rule& rb=touch?b.regular:(ratio<2?b.near:b.far);
 for(auto& xx:ra){
  V x=xx.p,xc=x-a.center;
  for(auto& yy:rb){
   V y=yy.p,yc=y-b.center;
   double r=length(x-y),wt=xx.w*yy.w;
   if(r<1.e-14){im.add(-k*wt,xc,yc);continue;}
   double s,c;sincos(k*r,&s,&c);double w=wt/r;
   re.add((c-double(local))*w,xc,yc);im.add(-s*w,xc,yc);
  }
 }
}
extern "C" void impedance(int T,const V* vertices,int N,const int* offset,const int* signed_edges,double k,int qual,C* Z){
 vector<Face> A;A.reserve(T);
 for(int i=0;i<T;i++)A.emplace_back(vertices+i*3,qual);
 double ki=1/(k*k);
 for(int i=0;i<T;i++){
  auto &a=A[i];
  for(int j=0;j<=i;j++){
   M re,im;auto &b=A[j];
   pairM(a,b,k,qual,re,im);
   for(int u=0;u<3;u++)for(int v=0;v<3;v++){
    V x=a.center-a.v[u],y=b.center-b.v[v];
    C z={re.at(x,y,ki),im.at(x,y,ki)};
    int p=3*i+u,q=3*j+v;
    for(int e=offset[p];e<offset[p+1];e++)for(int f=offset[q];f<offset[q+1];f++){
     int l=signed_edges[e],r=signed_edges[f],m=abs(l)-1,n=abs(r)-1;
     C val=(l>0)==(r>0)?z:-z;
     Z[(size_t)m*N+n]+=val;
     if(i!=j)Z[(size_t)n*N+m]+=val;
    }
   }
  }
 }
}
