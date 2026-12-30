// Limit this shortcut to the complete, bare 96-sided wall supplied by solve.py.
// Keep R9's near integration intact. Reuse disjoint block integrals by reflection
// across the first angular cell's bisector and by reciprocity (transpose).
#include "../../PO_REVIEW_9/R1/enhanced.cpp"
#include <cassert>
namespace {
void other(Block& to,const Block& from,bool flip,bool swap) {
    for(int i=0;i<4;i++) for(int j=0;j<4;j++) {
        int x=flip&&i<2?1-i:i,y=flip&&j<2?1-j:j;
        to.re[i][j]=swap?from.re[y][x]:from.re[x][y];
        to.im[i][j]=swap?from.im[y][x]:from.im[x][y];
    }
}
}
extern "C" void mirrored(const double* X,int nx,const int* ix,
                         const double* Y,int ny,const int* iy,
                         int rows,int cols,double k,int order,int near,int singular,
                         std::complex<double>* Z) {
    constexpr int M=96;
    assert(ny==nx*M && rows==3*nx-1 && cols==(2*nx-1)*M);
    // Marker 1 selects 3 only for disjoint pairs touching a graded row.
    bool polar_only=order==1;
    if(polar_only) order=3;
    Rule far=gauss(order),near_rule=gauss(near),singular_rule=gauss(singular);
    Rule polar=gauss(singular+1),smooth=gauss(near+1);
    Table x(X,nx,ix,far),y(Y,ny,iy,far);
    std::vector<Node> low;
    std::vector<Row> tol;
    if(polar_only) {
        Table base(Y,ny,iy,gauss(2));
        low.swap(base.samples);
        for (const auto& f:x.f) tol.emplace_back(f);
    }
    int nn=order*order;
    for(int i=0;i<nx;i++) {
        const Face& a=x.f[i];
        Row current(a);
        const Node* p=x.samples.data()+i*nn;
        for(int l=0;l<M;l++) for(int j=0;j<nx;j++) {
            int idx=l*nx+j;
            const Face& b=y.f[idx];
            double radius=1.2*(a.rad+b.rad);
            if((a.center-b.center).sq()<=radius*radius) {
                Block z(k);
                Row angle(b);
                if(current.same(angle))
                    same_row(z,a,b,current,angle,polar,smooth);
                else if(current.active||angle.active)
                    close(z,a,b,smooth,polar);
                else close(z,a,b,near_rule,singular_rule);
                z.scatter(a,b,cols,Z);
                continue;
            }
            if(i>j || l>M/2) continue;
            Block z(k);
            const Node *s=y.samples.data()+idx*nn,*r=p;
            int size=nn;
            if(polar_only && !current.active && !tol[j].active) {
                size=4;
                r=low.data()+i*size;
                s=low.data()+idx*size;
            }
            for(int h=0;h<size;h++) for(int t=0;t<size;t++)
                z.add(r[h],s[t],r[h].w*s[t].w);
            z.scatter(a,b,cols,Z);
            int rev=(M-l)%M;
            Block t(k);
            if(rev!=l) {
                other(t,z,true,false);
                t.scatter(a,y.f[rev*nx+j],cols,Z);
            }
            if(i!=j) {
                other(t,z,false,true);
                t.scatter(x.f[j],y.f[rev*nx+i],cols,Z);
                if(rev!=l) {
                    other(t,z,true,true);
                    t.scatter(x.f[j],y.f[l*nx+i],cols,Z);
                }
            }
        }
    }
}
