// Alternative quadrature for corresponding slim cells on concentric
// rings and quadrilaterals with a collapsed end. Other interactions use
// the original independent panel integral without modification.
#define panels panels_uniform
#include "panels.cpp"
#undef panels

namespace {
// Cluster the smaller meridional difference with a sinh substitution.
// The length scale is the transverse size relative to the meridian.
Rule graded(const Rule& q, double ratio) {
    if(ratio>.5) return q;
    ratio=std::max(ratio,1.e-6);
    double s=std::asinh(1/ratio);
    Rule out;
    out.reserve(q.size());
    for(auto a:q)
        out.push_back({ratio*std::sinh(s*a.x),a.w*ratio*s*std::cosh(s*a.x)});
    return out;
}

struct Row {
    bool active=false;
    bool collapse, reverse;
    Vec start,end;
    double breadth,length;
    explicit Row(const Face& f) {
        double l=(f.c[0]-f.c[1]).sq(),r=(f.c[3]-f.c[2]).sq();
        collapse=std::min(l,r)<1.e-20;
        reverse=r<1.e-20;
        if(!collapse) {
            // Identify the horizontal edges on a surface of revolution
            // about z. A generic bilinear patch uses the original rule.
            if(std::abs(f.c[0].z-f.c[1].z)>1.e-10 ||
               std::abs(f.c[3].z-f.c[2].z)>1.e-10 ||
               std::abs(f.c[0].sq()-f.c[1].sq())>1.e-10 ||
               std::abs(f.c[3].sq()-f.c[2].sq())>1.e-10) return;
        }
        start=(f.c[0]+f.c[1])*.5;
        end=(f.c[2]+f.c[3])*.5;
        length=std::sqrt((end-start).sq());
        breadth=std::sqrt(std::max(l,r));
        active=collapse || breadth<.6*length;
    }
    bool same(const Row& r) const {
        return active&&r.active&&collapse==r.collapse&&reverse==r.reverse&&
               std::abs(start.z-r.start.z)<1.e-10&&
               std::abs(end.z-r.end.z)<1.e-10&&
               std::abs(start.sq()-r.start.sq())<1.e-10&&
               std::abs(end.sq()-r.end.sq())<1.e-10&&
               std::abs(breadth-r.breadth)<1.e-10&&
               (!collapse||((reverse?end:start)-(reverse?r.end:r.start)).sq()<1.e-20);
    }
};

// For ordinary rows let d be the absolute meridional difference. At a
// pole split instead by the larger radial coordinate t and put the other
// radius at t*(1-d). Its Jacobian t cancels the extra apex singularity.
void radial(Block& z,const Face& a,const Face& b,const Row& r,
            double ua,double ub,double d,double w,const Rule& qt) {
    for(auto t:qt) {
        double lo=t.x*(1-d);
        double hi=r.collapse?t.x:lo+d;
        if(r.reverse){lo=1-lo;hi=1-hi;}
        double weight=w*t.w*(r.collapse?t.x:1-d);
        z.add(a.at(ua,lo,1),b.at(ub,hi,1),weight);
        z.add(a.at(ua,hi,1),b.at(ub,lo,1),weight);
    }
}

void same_row(Block& z,const Face& a,const Face& b,const Row& r,const Row& s,
              const Rule& q,const Rule& smooth) {
    int start=r.reverse?0:3, end=r.reverse?1:2;
    bool front=(a.c[start]-b.c[start]).sq()<1.e-20;
    bool back=(a.c[end]-b.c[end]).sq()<1.e-20;
    bool same=front&&back;
    bool ab=(a.c[end]-b.c[start]).sq()<1.e-20;
    bool ba=(a.c[start]-b.c[end]).sq()<1.e-20;
    if(!same&&!ab&&!ba) {
        // The azimuth intervals do not touch. Resolve the near-diagonal
        // ridge in the meridional variables without an edge split.
        double gap=std::sqrt(std::max((r.start-s.start).sq(),(r.end-s.end).sq()));
        Rule g=graded(smooth,gap/r.length);
        for(auto d:g) for(auto u:smooth) for(auto v:smooth)
            radial(z,a,b,r,u.x,v.x,d.x,u.w*v.w*d.w,smooth);
        return;
    }
    Rule g=graded(q,r.breadth/r.length);
    for(auto p:q) for(std::size_t j=0;j<q.size();j++) {
        G h=g[j],t=q[j];
        if(same) {
            // max(|ua-ub|,d) = p. Grade d only in the angular wedge.
            for(int i=0;i<2;i++) {
                double gap=i?p.x:p.x*t.x;
                double d=i?p.x*h.x:p.x;
                double weight=p.w*(i?h.w:t.w)*p.x*(1-gap);
                for(auto u:q) {
                    double x=u.x*(1-gap),y=x+gap;
                    radial(z,a,b,r,x,y,d,weight*u.w,q);
                    radial(z,a,b,r,y,x,d,weight*u.w,q);
                }
            }
        } else {
            // max(distance of ua from edge, distance of ub, d) = p.
            for(auto v:q) for(int i=0;i<3;i++){
                double x=i==0?p.x:p.x*v.x;
                double y=i==1?p.x:p.x*(i==0?v.x:t.x);
                double d=i==2?p.x:p.x*h.x;
                double weight=p.w*v.w*(i==2?t.w:h.w)*p.x*p.x;
                radial(z,a,b,r,ab?1-x:x,ab?y:1-y,d,weight,q);
            }
        }
    }
}
} // namespace

extern "C" void panels(const double* X,int nx,const int* ix,
                       const double* Y,int ny,const int* iy,
                       int rows,int cols,double k,int order,int near,int singular,
                       std::complex<double>* Z) {
    (void)rows;
    Rule far=gauss(order),near_rule=gauss(near),singular_rule=gauss(singular);
    Rule polar=gauss(singular+1),smooth=gauss(near+1);
    Table x(X,nx,ix,far), y(Y,ny,iy,far);
    std::vector<Row> yr;
    yr.reserve(y.f.size());
    for(const Face& face:y.f) yr.emplace_back(face);
    int nn=order*order;
    for(std::size_t i=0;i<x.f.size();i++) {
        const Face& a=x.f[i];
        Row current(a);
        const Node* p=x.samples.data()+i*nn;
        for(std::size_t j=0;j<y.f.size();j++) {
            const Face& b=y.f[j];
            Block z(k);
            double radius=1.2*(a.rad+b.rad);
            if((a.center-b.center).sq()<=radius*radius) {
                if(current.same(yr[j]))
                    same_row(z,a,b,current,yr[j],polar,smooth);
                else if(current.active||yr[j].active)
                    close(z,a,b,smooth,polar);
                else close(z,a,b,near_rule,singular_rule);
            } else {
                const Node *s=y.samples.data()+j*nn;
                for(int h=0;h<nn;h++) for(int l=0;l<nn;l++)
                    z.add(p[h],s[l],p[h].w*s[l].w);
            }
            z.scatter(a,b,cols,Z);
        }
    }
}
