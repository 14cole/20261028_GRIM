// Independent bilinear quadrilateral EFIE integrals on [0,1]^2.
// The Piola surface Jacobian cancels against the area element. Each of the
// four testing functions has unit outward flux and reference divergence 1.
#include <algorithm>
#include <cmath>
#include <complex>
#include <cstddef>
#include <vector>

namespace {
constexpr double pi = 3.14159265358979323846;
struct G { double x,w; };
using Rule = std::vector<G>;
Rule gauss(int n) {
    Rule g(n);
    for (int i=0;i<(n+1)/2;i++) {
        double x=std::cos(pi*(i+.75)/(n+.5)), dp=0;
        for (int it=0;it<30;it++) {
            double f=1,p=0;
            for(int j=1;j<=n;j++) {
                double r=((2*j-1)*x*f-(j-1)*p)/j;
                p=f; f=r;
            }
            dp=n*(p-x*f)/(1-x*x);
            double dx=f/dp;
            if(std::abs(dx)<2e-16) break;
            x-=dx;
        }
        double w=1/((1-x*x)*dp*dp);
        g[i]={.5*(1-x),w}; g[n-1-i]={.5*(1+x),w};
    }
    return g;
}
struct Vec {
    double x,y,z;
    Vec operator+(Vec a)const{return {x+a.x,y+a.y,z+a.z};}
    Vec operator-(Vec a)const{return {x-a.x,y-a.y,z-a.z};}
    Vec operator*(double a)const{return {x*a,y*a,z*a};}
    double sq()const{return x*x+y*y+z*z;}
};
struct Node {
    Vec p;
    double w;
    double x[4], y[4], z[4];
};
constexpr int left[4]={0,1,0,3},right[4]={3,2,1,2};
struct Face {
    Vec c[4], du,dv,bend,center;
    double rad;
    int e[4];
    Face(const double *p,const int *ix) {
        center={0,0,0};
        for(int i=0;i<4;i++){
            e[i]=ix[i];
            c[i]={p[3*i],p[3*i+1],p[3*i+2]};
            center=center+c[i]*.25;
        }
        du=c[1]-c[0]; dv=c[3]-c[0]; bend=c[2]-c[3]-du;
        rad=0;
        for(auto v:c) rad=std::max(rad,(v-center).sq());
        rad=std::sqrt(rad);
    }
    Node at(double u,double v,double w)const {
        Vec a=du+bend*v, b=dv+bend*u;
        return {c[0]+a*u+dv*v,w,
            {(u-1)*a.x,u*a.x,(v-1)*b.x,v*b.x},
            {(u-1)*a.y,u*a.y,(v-1)*b.y,v*b.y},
            {(u-1)*a.z,u*a.z,(v-1)*b.z,v*b.z}};
    }
    // Distance d from an edge. The increasing tangent coordinate runs
    // from c[left[side]] to c[right[side]].
    Node edge(int side,double d,double t)const {
        if(side&1) d=1-d;
        return side<2 ? at(d,t,1) : at(t,d,1);
    }
    Node corner(int i,double a,double b)const {
        return at(i==1||i==2 ? 1-a : a, i>=2 ? 1-b : b, 1);
    }
};
struct Table {
    std::vector<Face> f;
    std::vector<Node> samples;
    Table(const double *p,int n,const int *ix,const Rule& q) {
        f.reserve(n);
        samples.reserve(n*q.size()*q.size());
        for(int i=0;i<n;i++) {
            auto s=ix+4*i;
            if(!(s[0]||s[1]||s[2]||s[3])) continue;
            f.emplace_back(p+12*i,s);
            for(auto u:q) for(auto v:q)
                samples.push_back(f.back().at(u.x,v.x,u.w*v.w));
        }
    }
};
struct Block {
    double re[4][4]={}, im[4][4]={};
    double k,ik2;
    explicit Block(double k): k(k),ik2(1/(k*k)) {}
    void add(const Node& a,const Node& b,double weight) {
        double r=std::sqrt((a.p-b.p).sq());
        double scale=weight/(4*pi*r);
        double cr=scale*std::cos(k*r),ci=-scale*std::sin(k*r);
        for(int i=0;i<4;i++) {
            for(int j=0;j<4;j++) {
                double v=a.x[i]*b.x[j]+a.y[i]*b.y[j]+a.z[i]*b.z[j]-ik2;
                re[i][j]+=cr*v; im[i][j]+=ci*v;
            }
        }
    }
    void scatter(const Face& a,const Face& b,int cols,std::complex<double>* z)const {
        for(int i=0;i<4;i++) if(a.e[i]){
            auto row=z+std::size_t(std::abs(a.e[i])-1)*cols;
            for(int j=0;j<4;j++) if(b.e[j]) {
                double s=(a.e[i]<0)==(b.e[j]<0)?1:-1;
                row[std::abs(b.e[j])-1]+=std::complex<double>(s*re[i][j],s*im[i][j]);
            }
        }
    }
};
// Ordered pairs of points in one square. Partition by signs of both
// differences and then which absolute difference is larger.
void self(Block& z,const Face& a,const Rule& q) {
    for(auto r:q) for(auto t:q) for(int axis=0;axis<2;axis++) {
        double du=axis?r.x:r.x*t.x, dv=axis?r.x*t.x:r.x;
        double w=r.w*t.w*r.x*(1-du)*(1-dv);
        for(auto x:q) for(auto y:q) {
            double u=x.x*(1-du),v=y.x*(1-dv);
            double weight=w*x.w*y.w;
            Node p=a.at(u,v,1),s=a.at(u+du,v+dv,1);
            Node h=a.at(u+du,v,1),g=a.at(u,v+dv,1);
            z.add(p,s,weight); z.add(s,p,weight);
            z.add(g,h,weight); z.add(h,g,weight);
        }
    }
}
// Shared edge. Split by the largest of the two normal distances and
// the absolute tangent difference, with the sign of the latter explicit.
void edge(Block& z,const Face& a,const Face& b,int i,int j,bool reverse,const Rule& q) {
    for(auto r:q) for(auto t:q) for(auto s:q) for(int m=0;m<3;m++) {
        double da=m==0?r.x:r.x*t.x, db=m==1?r.x:r.x*s.x;
        double delta=m==2?r.x:r.x*(m==0?t.x:s.x);
        double w=r.w*t.w*s.w*r.x*r.x*(1-delta);
        for(auto x:q){
            double lo=x.x*(1-delta),hi=lo+delta;
            z.add(a.edge(i,da,lo),b.edge(j,db,reverse?1-hi:hi),w*x.w);
            z.add(a.edge(i,da,hi),b.edge(j,db,reverse?1-lo:lo),w*x.w);
        }
    }
}
// All angles on a collapsed edge share the same pole. Only the two
// distances away from the pole need to be scaled in this case.
void pole(Block& z,const Face& a,const Face& b,int i,int j,const Rule& q){
    for(auto r:q) for(auto t:q) for(auto x:q) for(auto y:q) {
        double w=r.w*t.w*x.w*y.w*r.x;
        z.add(a.edge(i,r.x,x.x),b.edge(j,r.x*t.x,y.x),w);
        z.add(a.edge(i,r.x*t.x,x.x),b.edge(j,r.x,y.x),w);
    }
}
void vertex(Block& z,const Face& a,const Face& b,int i,int j,const Rule& q){
    for(auto r:q) for(auto t:q) for(auto x:q) for(auto y:q) {
        double w=r.w*t.w*x.w*y.w*r.x*r.x*r.x;
        double p=r.x,u=p*t.x,v=p*x.x,s=p*y.x;
        z.add(a.corner(i,p,u),b.corner(j,v,s),w);
        z.add(a.corner(i,u,p),b.corner(j,v,s),w);
        z.add(a.corner(i,u,v),b.corner(j,p,s),w);
        z.add(a.corner(i,u,v),b.corner(j,s,p),w);
    }
}
void close(Block& z,const Face& a,const Face& b,const Rule& q,const Rule& singular) {
    bool match[4][4];
    int ia=-1,ib=-1;
    for(int i=0;i<4;i++) for(int j=0;j<4;j++) {
        match[i][j]=(a.c[i]-b.c[j]).sq()<1e-20;
        if(match[i][j]) {ia=i;ib=j;}
    }
    if(ia>=0) {
        if(match[0][0]&&match[1][1]&&match[2][2]&&match[3][3]){
            self(z,a,singular);
            return;
        }
        int pa=-1,pb=-1;
        for(int i=0;i<4;i++) for(int j=0;j<4;j++) {
            int u=left[i],v=right[i],x=left[j],y=right[j];
            bool same=match[u][x]&&match[v][y];
            bool rev=match[u][y]&&match[v][x];
            if(same&&rev){pa=i;pb=j;continue;}
            if(same||rev) {edge(z,a,b,i,j,rev,singular);return;}
        }
        if(pa>=0) {pole(z,a,b,pa,pb,q);return;}
        vertex(z,a,b,ia,ib,q);
        return;
    }
    for(auto x:q) for(auto y:q) {
        Node p=a.at(x.x,y.x,1);
        for(auto t:q) for(auto s:q)
            z.add(p,b.at(t.x,s.x,1),x.w*y.w*t.w*s.w);
    }
}
} // namespace

// Face coordinates are [00,10,11,01]. Sides are [u=0,u=1,v=0,v=1].
// Arrays are row-major, with signed 1-based edge numbers, 0 meaning ignored.
// Z is an accumulator. When X=Y all ordered pairs are still visited.
extern "C" void panels(const double* X,int nx,const int* ix,
                       const double* Y,int ny,const int* iy,
                       int rows,int cols,double k,int order,int near,int singular,
                       std::complex<double>* Z) {
    (void)rows;
    Rule far=gauss(order),near_rule=gauss(near),singular_rule=gauss(singular);
    Table x(X,nx,ix,far), y(Y,ny,iy,far);
    int nn=order*order;
    for(std::size_t i=0;i<x.f.size();i++) {
        const Face& a=x.f[i];
        const Node* p=x.samples.data()+i*nn;
        for(std::size_t j=0;j<y.f.size();j++) {
            const Face& b=y.f[j];
            Block z(k);
            double radius=1.2*(a.rad+b.rad);
            if((a.center-b.center).sq()<=radius*radius) {
                close(z,a,b,near_rule,singular_rule);
            } else {
                const Node *s=y.samples.data()+j*nn;
                for(int h=0;h<nn;h++) for(int l=0;l<nn;l++)
                    z.add(p[h],s[l],p[h].w*s[l].w);
            }
            z.scatter(a,b,cols,Z);
        }
    }
}
