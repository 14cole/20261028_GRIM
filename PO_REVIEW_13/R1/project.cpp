// Direct projection onto a single angular pair. Share only the R9 close rules.
#include "../../PO_REVIEW_9/R1/enhanced.cpp"
#include <array>
using C=std::complex<double>;
using Mat=std::array<C,9>;
struct Sample { Vec x,u,v; double w,t,b; };
struct Cell {
    Face face;
    Row row;
    std::vector<Sample> q;
    Cell(const double* p,const int* ix,const Rule& g):face(p,ix),row(face) {
        for (auto x:g) for (auto y:g){
            // Differentiate the interpolation on the two pairs of opposite sides.
            auto* a=face.c;
            auto l=a[0]*(1-y.x)+a[3]*y.x,r=a[1]*(1-y.x)+a[2]*y.x;
            auto v=(a[3]-a[0])*(1-x.x)+(a[2]-a[1])*x.x;
            q.push_back({l*(1-x.x)+r*x.x,r-l,v,x.w*y.w,2*x.x-1,y.x});
        }
    }
};
inline double dot(Vec a,Vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
struct Rule6 {
    double h,s,c,d,co,si,kk,k;
    double charge[9];
    Rule6(double a,int j,double w):h(cos(a/2)),s(sin(a/2)),c(cos(j*a)),d(sin(j*a)),
        co(h*c),si(s*d),kk(1/(w*w)),k(w) {
        C q[]={C(2*s,0),-1.,1.};
        for(int u=0;u<3;u++)for(int v=0;v<3;v++)
            charge[3*u+v]=kk*real(C(c,d)*q[u]*conj(q[v]));
    }
    // The angular bisector convention turns each pair of opposite source
    // rotations into twice a real weighting of the complex scalar Green function.
    void sum(const Cell& a,const Cell& b,Mat& z,double f)const{
        double xr[9]={},xi[9]={};
        for(auto &u:a.q)for(auto &v:b.q){
            double R=sqrt((u.x-v.x).sq());
            double p=dot(u.u,v.u)*((h*h+s*s*u.t*v.t)*c + h*s*d*(u.t-v.t));
            double r=dot(u.u,v.v)*(s*c*u.t-h*d);
            double t=dot(u.v,v.u)*(s*c*v.t+h*d);
            double l=dot(u.v,v.v)*c;
            double w[9]={p,r*(1-v.b),r*v.b,t*(1-u.b),l*(1-u.b)*(1-v.b),l*(1-u.b)*v.b,
                         t*u.b,l*u.b*(1-v.b),l*u.b*v.b};
            double sc=u.w*v.w/R, re=sc*cos(k*R),im=-sc*sin(k*R);
            for(int j=0;j<9;j++){
                double g=w[j]-charge[j];
                xr[j]+=re*g;xi[j]+=im*g;
            }
        }
        for(int j=0;j<9;j++)z[j]+=C(xr[j],xi[j])*(f/(4*pi));
    }
    void local(const Block& b,Mat& z,double factor)const{
        C g[]={C(s,-h),C(s,h),-1.,1.};
        for(int r=0;r<4;r++)for(int t=0;t<4;t++){
            int i=std::max(0,r-1),j=std::max(0,t-1);
            z[3*i+j]+=factor*real(C(c,d)*g[r]*conj(g[t]))*C(b.re[r][t],b.im[r][t]);
        }
    }
};
extern "C" void projected(const double* p,int L,int first,int last,int mode,double k,int far,int near,int singular,C* Z){
    const int ix[]={1,2,3,4},N=2*L-1;
    const auto g=gauss(far),q=gauss(near),t=gauss(singular),pol=gauss(singular+1),sm=gauss(near+1);
    std::vector<Cell> cells;
    std::vector<Rule6> rule;
    cells.reserve(49*L);
    for(int a=0;a<=48;a++){
        rule.emplace_back(2*pi*mode/96,a,k);
        for(int i=0;i<L;i++)cells.emplace_back(p+12*(a*L+i),ix,g);
    }
    std::vector<Mat> repeat(last-first);
    for(int i=0;i<L;i++) for(int j=i;j<L;j++){
        Mat v={};
        if(i>first && j<last)v=repeat[j-i];
        else {
            const Cell& A=cells[i];
            for(int a=0;a<=48;a++){
                const Cell& B=cells[a*L+j];
                double radius=1.2*(A.face.rad+B.face.rad);
                double factor=(a==0 || a==48)?1.:2.;
                if((A.face.center-B.face.center).sq()>radius*radius)
                    rule[a].sum(A,B,v,factor);
                else{
                    Block b(k);
                    if(A.row.same(B.row))same_row(b,A.face,B.face,A.row,B.row,pol,sm);
                    else if(A.row.active||B.row.active)close(b,A.face,B.face,sm,pol);
                    else close(b,A.face,B.face,q,t);
                    rule[a].local(b,v,factor);
                }
            }
            if(i==first && j<last)repeat[j-i]=v;
        }
        for(int r=0;r<3;r++)for(int t1=0;t1<3;t1++){
            int u=r==0?i:L+i+r-2, w=t1==0?j:L+j+t1-2;
            if((r==1 && i==0)||(t1==1 && j==0)||u==N||w==N)continue;
            Z[u*N+w]+=v[3*r+t1];
            if(i!=j)Z[w*N+u]+=v[3*r+t1];
        }
    }
}
