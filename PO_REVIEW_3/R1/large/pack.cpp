// Reciprocal packing of the Galerkin electric-field matrix. The panel moments
// and singular correction are exactly the external Round 1 expressions.
#include "orbit.cpp"
#include <vector>
#include <array>
#include <cstdint>
#include <omp.h>
using S=std::complex<float>;
using L=std::int64_t;
constexpr int tile=96;
struct Row { int e[3],sign[3],seg[3],maxe; };
inline L offset(L i,L n) { return i*(2*n-i+1)/2; }
extern "C" void pack(const V* p,int nt,int n,const int*edges,const Q*far,int nf,
     const Q*near,int ng,const Q*hi,int nh,double k,S*Z,const int*perm,int sectors,int workers) {
 std::vector<T> panels(nt);
 std::vector<Row> data(nt);
 std::vector<std::vector<int>> rows((n+tile-1)/tile);
 for(int i=0;i<nt;++i) {
  panels[i].init(p+3*i);
  auto &r=data[i]; r.maxe=-1;
  for(int a=0;a<3;++a) {
   int h=edges[3*i+a],m=perm[abs(h)-1];
   r.sign[a]=((h>0)==(m>0)?1:-1);
   r.e[a]=(abs(m)-1)%n; r.seg[a]=(abs(m)-1)/n;
   r.maxe=std::max(r.maxe,r.e[a]);
   if(!r.seg[a]){
    auto &q=rows[r.e[a]/tile];
    if(q.empty()||q.back()!=i)q.push_back(i);
   }
  }
 }
 #pragma omp parallel for schedule(dynamic,1) num_threads(workers)
 for(int block=0;block<(int)rows.size();++block) {
  int start=block*tile,stop=std::min(start+tile,n);
  L head=offset(start,n),len=offset(stop,n)-head;
  std::vector<C> buf(len*sectors);
  for(int i:rows[block]) {
   const T&A=panels[i]; const Row&u=data[i];int first=stop;
   for(int a=0;a<3;a++) if(!u.seg[a]&&u.e[a]>=start)first=std::min(first,u.e[a]);
   for(int j=0;j<nt;++j) {
    const Row&v=data[j]; if(v.maxe<first)continue;
    const T&B=panels[j];Moment m;
    double ratio=mag(A.o-B.o)/(A.rad+B.rad);
    bool singular=ratio<1.15;
    if(singular){
     laplace(m,A,B,hi,nh,false);laplace(m,B,A,hi,nh,true);
    }
    int nq=ratio<2.6?ng:nf;
    const Q*q=ratio<2.6?near:far;
    for(int a=0;a<nq;a++){
     V x=q[a].point(A);
     for(int b=0;b<nq;b++){
      V y=q[b].point(B);double R=mag(x-y);
      C f=R<1e-15?C(0,-k):C((cos(k*R)-singular)/R,-sin(k*R)/R);
      m.add((x-A.o)*.5,(y-B.o)*.5,f*(q[a].w*q[b].w));
     }
    }
    for(int a=0;a<3;a++) {
     int r=u.e[a]; if(u.seg[a]||r<start||r>=stop)continue;
     const L base=offset(r,n)-head-r;
     for(int b=0;b<3;b++) if(v.e[b]>=r)
      buf[(base+v.e[b])*sectors+v.seg[b]]+=m.eval(A.g[a],B.g[b],1/(k*k))*(u.sign[a]*v.sign[b]/(4*M_PI));
    }
   }
  }
  for(L j=0;j<len*sectors;j++)Z[head*sectors+j]=S(buf[j]);
 }
}
// Expand a single Fourier block. Transpose (without conjugation) reverses the mode.
extern "C" void unpack(const S *Z, C *U, int n, int sectors, int mode, int workers) {
 C phase[4];
 for(int k=0;k<sectors;++k)phase[k]=std::polar(1.,2*M_PI*mode*k/sectors);
 #pragma omp parallel for schedule(dynamic,16) num_threads(workers)
 for(L i=0;i<n;++i)for(L j=i;j<n;++j){
  C x=0,y=0; const S* a=Z+sectors*(offset(i,n)+j-i);
  for(int s=0;s<sectors;++s){x+=C(a[s])*phase[s];y+=C(a[s])*std::conj(phase[s]);}
  U[i+n*j]=x;
  if(i!=j)U[j+n*i]=y;
 }
}
