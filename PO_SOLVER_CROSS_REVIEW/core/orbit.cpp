// Galerkin EFIE. Unit edge flux RWG, normalized area measure.
// Coordinate-independent directions from line moments and solid angle.
#include <cmath>
#include <complex>
#include <algorithm>
using C=std::complex<double>;
struct V {
 double x,y,z;
 V operator+(V b)const{return {x+b.x,y+b.y,z+b.z};}
 V operator-(V b)const{return {x-b.x,y-b.y,z-b.z};}
 V operator*(double b)const{return {x*b,y*b,z*b};}
};
double dot(V a,V b){return a.x*b.x+a.y*b.y+a.z*b.z;}
V cross(V a,V b){return {a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};}
double mag(V a){return sqrt(dot(a,a));}
struct T{
 V a[3],n,o,t[3],out[3],g[3];double area,l[3],rad;
 void init(const V* p){
  o=(p[0]+p[1]+p[2])*(1./3);
  n=cross(p[1]-p[0],p[2]-p[0]);area=.5*mag(n); n=n*(.5/area);
  rad=0;
  for(int i=0;i<3;i++){
   a[i]=p[i]; V e=p[(i+1)%3]-p[i];l[i]=mag(e);t[i]=e*(1/l[i]);out[i]=cross(t[i],n);
   rad=std::max(rad,mag(a[i]-o));g[i]=(o-p[i])*.5;
  }
 }
};
struct Moment{
 C w=0,r[3]={},s[3]={},rs=0;
 void add(V u,V v,C f){
  w+=f;r[0]+=f*u.x;r[1]+=f*u.y;r[2]+=f*u.z;
  s[0]+=f*v.x;s[1]+=f*v.y;s[2]+=f*v.z;
  rs+=f*dot(u,v);
 }
 C eval(V p,V q,double ik2)const{
  return (dot(p,q)-ik2)*w+rs+s[0]*p.x+s[1]*p.y+s[2]*p.z+r[0]*q.x+r[1]*q.y+r[2]*q.z;
 }
};
struct Q{double a,b,c,w; V point(const T&t)const{return t.a[0]*a+t.a[1]*b+t.a[2]*c;}};
// Integrate the 1/R kernel over inner triangle analytically at each outer node.
void laplace(Moment& m,const T&A,const T&B,const Q*q,int count,bool rev){
 for(int i=0;i<count;i++){
  V p=q[i].point(A),u[3];double r[3];
  for(int j=0;j<3;j++){u[j]=B.a[j]-p;r[j]=mag(u[j]);}
  double h=dot(u[0],B.n);
  double val=0; V first={0,0,0};
  if(std::abs(h)>B.rad*1e-12){
   double den=r[0]*r[1]*r[2]+r[0]*dot(u[1],u[2])+r[1]*dot(u[0],u[2])+r[2]*dot(u[0],u[1]);
   val=-2*std::abs(h)*atan2(2*B.area*std::abs(h),den);
  }
  for(int j=0;j<3;j++){
   int l=(j+1)%3;
   double a=dot(u[j],B.t[j]),b=a+B.l[j],d=dot(u[j],B.out[j]);
   double R=r[j]+r[l];
   double L=log1p(2*B.l[j]/std::max(1e-300,R-B.l[j]));
   val+=d*L;
   first=first+B.out[j]*(.5*(b*r[l]-a*r[j]+(h*h+d*d)*L));
  }
  V x=(p-A.o)*.5,y=((p-B.o+B.n*h)*val+first)*.5;
  double scale=.5*q[i].w/B.area;
  V rA=x*val,rB=y;
  if(rev)std::swap(rA,rB);
  m.w+=scale*val;m.rs+=scale*dot(x,y);
  m.r[0]+=scale*rA.x;m.r[1]+=scale*rA.y;m.r[2]+=scale*rA.z;
  m.s[0]+=scale*rB.x;m.s[1]+=scale*rB.y;m.s[2]+=scale*rB.z;
 }
}
extern "C" void orbit(const V*p,int nt,int ne,const int*edges,const Q*far,int nf,const Q*near,int ng,const Q*hi,int nh,double k,C*Z,const int*perm,int cnt){
 T* t=new T[nt];
 for(int i=0;i<nt;i++)t[i].init(p+3*i);
 for(int i=0;i<nt;i++){
  bool rep=false;
  for(int a=0;a<3;a++)rep|=abs(perm[abs(edges[i*3+a])-1])<=cnt;
  if(!rep)continue;
  for(int j=0;j<nt;j++){
  const T&A=t[i];const T&B=t[j];Moment m;
  double ratio=mag(A.o-B.o)/(A.rad+B.rad);
  bool singular=ratio<1.15;
  if(singular){
   laplace(m,A,B,hi,nh,false);laplace(m,B,A,hi,nh,true);
  }
  bool fine=ratio<2.6;
  int n=fine?ng:nf;
  const Q*q=fine?near:far;
  for(int a=0;a<n;a++){
   V x=q[a].point(A);
   for(int b=0;b<n;b++){
    V y=q[b].point(B);double R=mag(x-y);
    C f=R<1e-15?C(0,-k):C((cos(k*R)-singular)/R,-sin(k*R)/R);
    m.add((x-A.o)*.5,(y-B.o)*.5,f*(q[a].w*q[b].w));
   }
  }
  for(int a=0;a<3;a++)for(int b=0;b<3;b++){
   int x=edges[3*i+a],y=edges[3*j+b];
   int u=perm[abs(x)-1],v=perm[abs(y)-1];
   if(abs(u)>cnt)continue;
   x=(x>0?1:-1)*(u>0?1:-1);y=(y>0?1:-1)*(v>0?1:-1);
   u=abs(u)-1;v=abs(v)-1;
   C z=m.eval(A.g[a],B.g[b],1/(k*k))*(((x>0)==(y>0)?1:-1)/(4*M_PI));
   Z[long(u)*ne+v]+=z;
  }
 }
 } delete[]t;
}
