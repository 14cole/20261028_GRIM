// Equal-weight combined field. The tested magnetic operator is not reciprocal.
// Store full sector rows, with one Fourier block factored at a time.
#include "pack.cpp"
namespace mf {
#include "magnetic.cpp"
}
inline mf::V as_m(V v) { return {v.x,v.y,v.z}; }
extern "C" void cfpack(const V* p,int nt,int n,const int*edges,const Q*far,int nf,
     const Q*near,int ng,const Q*hi,int nh,double k,S*Z,const int*perm,int sectors,int workers) {
 std::vector<T> panels(nt);
 std::vector<mf::Panel> mag_pan(nt);
 std::vector<Row> data(nt);
 std::vector<std::vector<int>> rows((n+tile-1)/tile);
 for(int i=0;i<nt;++i) {
  panels[i].init(p+3*i);
  mf::V tri[3];
  for(int a=0;a<3;++a)tri[a]=as_m(p[i*3+a]);
  mag_pan[i].init(tri);
  auto &r=data[i];
  for(int a=0;a<3;++a) {
   int h=edges[3*i+a],m=perm[abs(h)-1];
   r.sign[a]=((h>0)==(m>0)?1:-1);
   r.e[a]=(abs(m)-1)%n; r.seg[a]=(abs(m)-1)/n;
   if(!r.seg[a]){
    auto &q=rows[r.e[a]/tile];
    if(q.empty()||q.back()!=i)q.push_back(i);
   }
  }
 }
 #pragma omp parallel for schedule(dynamic,1) num_threads(workers)
 for(int block=0;block<(int)rows.size();++block) {
  int start=block*tile,stop=std::min(start+tile,n);
  L head=L(start)*n,len=L(stop-start)*n;
  std::vector<C> buf(len*sectors);
  for(int i:rows[block]) {
   const T&A=panels[i]; const Row&u=data[i];
   for(int j=0;j<nt;++j) {
    const Row&v=data[j];
    const T&B=panels[j];Moment m;
    double ratio=mag(A.o-B.o)/(A.rad+B.rad);
    bool singular=ratio<1.15;
    C z[3][3]={};
    bool magnetic=i!=j && !(std::abs(dot(A.n,B.n))>1.-1.e-13 && std::abs(dot(A.n,B.o-A.o))<A.rad*1.e-10);
    if(i==j)for(int a=0;a<3;a++)for(int b=0;b<3;b++)for(int s=0;s<nf;s++){
       V x=far[s].point(A);z[a][b]+=far[s].w*dot(x-A.a[a],x-A.a[b])/(8*A.area);
    }
    if(singular){
     laplace(m,A,B,hi,nh,false);laplace(m,B,A,hi,nh,true);
     if(magnetic)for(int s=0;s<nh;s++){
       auto x=as_m(hi[s].point(A));
       mf::contract(z,x,mag_pan[i],mag_pan[j],mf::integral_gradient(x,mag_pan[j]),{0,0,0},hi[s].w/(16*M_PI));
     }
    }
    int nq=ratio<2.6?ng:nf;
    const Q*q=ratio<2.6?near:far;
    for(int a=0;a<nq;a++){
     V x=q[a].point(A),gr={},gi={};
     for(int b=0;b<nq;b++){
      V y=q[b].point(B),h=y-x;double R=mag(h),t=k*R;
      double ca=cos(t),sa=sin(t);
      C f=R<1e-15?C(0,-k):C((ca-singular)/R,-sa/R);
      m.add((x-A.o)*.5,(y-B.o)*.5,f*(q[a].w*q[b].w));
      if(magnetic) {
        double w=q[b].w/(R*R*R);
        gr=gr+h*((ca+t*sa-double(singular))*w);
        gi=gi+h*((t*ca-sa)*w);
      }
     }
     if(magnetic)mf::contract(z,as_m(x),mag_pan[i],mag_pan[j],as_m(gr),as_m(gi),q[a].w/(16*M_PI));
    }
    for(int a=0;a<3;a++) {
     int r=u.e[a]; if(u.seg[a]||r<start||r>=stop)continue;
     const L base=L(r-start)*n;
     for(int b=0;b<3;b++) {
      C entry=m.eval(A.g[a],B.g[b],1/(k*k))*C(0.,k/(4*M_PI))+z[a][b];
      buf[(base+v.e[b])*sectors+v.seg[b]]+=entry*(.5*u.sign[a]*v.sign[b]);
     }
    }
   }
  }
  for(L j=0;j<len*sectors;j++)Z[head*sectors+j]=S(buf[j]);
 }
}
extern "C" void cfunpack(const S *Z, C *U, int n, int sectors, int mode, int workers) {
 C phase[4];
 for(int k=0;k<sectors;++k)phase[k]=std::polar(1.,2*M_PI*mode*k/sectors);
 #pragma omp parallel for schedule(dynamic,32) num_threads(workers)
 for(L i=0;i<n;++i)for(L j=0;j<n;++j){
  C x=0; const S* a=Z+sectors*(i*n+j);
  for(int s=0;s<sectors;++s)x+=C(a[s])*phase[s];
  U[i+n*j]=x;
 }
}
