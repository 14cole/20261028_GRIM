// Interior electric rows for normalized physical fluxes on triangles
// and on the two open round ends. Form G J + grad(G) div(J)/k^2.
#include "../../PO_REVIEW_9/R1/panels.cpp"

using C = std::complex<double>;
constexpr C I(0.,1.);

extern "C" void band_rows(const Vec *xyz, const int *ix, int nt, int N, const Vec *sites,
                           int n, double k, int degree, int close, C *out) {
    const auto far = gauss(degree), near = gauss(close);
    for (int f=0; f<nt; f++) {
        const Vec *p=xyz+f*3;
        Vec center=(p[0]+p[1]+p[2])*(1./3.);
        double r2=0.;
        for (int i=0;i<3;i++) r2=std::max(r2,(p[i]-center).sq());
        for (int j=0;j<n;j++) {
            const auto &rule=(sites[j]-center).sq()<16*r2?near:far;
            C acc[3][3]{};
            for (auto u:rule) for (auto v:rule) {
                Vec a=p[0]*u.x+(p[1]*v.x+p[2]*(1-v.x))*(1-u.x);
                Vec d=sites[j]-a;
                double R=std::sqrt(d.sq()),x=k*R;
                C g=std::polar(u.w*v.w*(1-u.x)/(4*pi*R),-x);
                C h=-2.*g*C(1.,x)/(x*x);
                // Reference area = 1/2.  The RWG divergence integrates to one.
                for (int s=0;s<3;s++) {
                    Vec w=a-p[s];
                    acc[s][0]+=g*w.x+h*d.x;
                    acc[s][1]+=g*w.y+h*d.y;
                    acc[s][2]+=g*w.z+h*d.z;
                }
            }
            for(int s=0;s<3;s++){
                int e=ix[3*f+s];
                C *q=out+3L*j*N+std::abs(e)-1;
                for (int l=0;l<3;l++) q[l*N]+=(e>0?1.:-1.)*acc[s][l];
            }
        }
    }
}

// Positive signed current harmonics multiply exp(+i m phi).
// Cosine moments are evaluated on the full, even trapezoidal ring.
// The derivative in the azimuthal divergence is +i m.
extern "C" void end_rows(const double *nodes, int N, const Vec *sites, int n,
                          double k, int degree, int angles, const int *modes, int count, int stride, C *out) {
    const auto rule=gauss(degree);
    std::vector<double> table((angles/2+1)*42);
    for(int i=0;i<=angles/2;i++)for(int m=0;m<42;m++)
        table[i*42+m]=std::cos(2*pi*i*m/angles);
    for(int j=0;j<n;j++) {
        double phi=std::atan2(sites[j].y,sites[j].x);
        double c=std::cos(phi),s=std::sin(phi);
        double r0=std::hypot(sites[j].x,sites[j].y);
        C phase[81];
        for (int i=0;i<count;i++) phase[i]=std::polar(1.,modes[i]*phi);
        for(int l=0;l<N-1;l++) {
            double ra=nodes[2*l],za=nodes[2*l+1];
            double dr=nodes[2*l+2]-ra,dz=nodes[2*l+3]-za;
            double length=std::hypot(dr,dz);
            for(auto u:rule) {
                double r=ra+u.x*dr,z=za+u.x*dz;
                C G[42]{}, D[42]{};
                for(int i=0;i<=angles/2;i++) {
                    double *cs=&table[i*42];
                    double R=std::sqrt((r0-r)*(r0-r)+(sites[j].z-z)*(sites[j].z-z)
                                         +2*r*r0*(1-cs[1]));
                    double x=k*R;
                    C g=std::polar(u.w*(i>0&&i<angles/2?1.:.5)/(angles*R),-x);
                    C d=-g*C(1.,x)/(x*x);
                    for(int m=0;m<42;m++){
                        G[m]+=cs[m]*g;
                        D[m]+=cs[m]*d;
                    }
                }
                for(int b=0;b<count;b++) {
                    int m=modes[b], a=std::abs(m), up=std::abs(m+1), lo=std::abs(m-1);
                    C gc=(G[up]+G[lo])*.5,gs=(G[up]-G[lo])*C(0.,-.5);
                    C dc=(D[up]+D[lo])*.5,ds=(D[up]-D[lo])*C(0.,-.5);
                    C x=r0*D[a]-r*dc, y=-r*ds, w=(sites[j].z-z)*D[a];
                    C *base=out+(b*n+j)*3L*stride+l;
                    for(int h=0;h<2;h++){
                        double T=h?u.x:1-u.x;
                        double div=dr*T+(h?r:-r);
                        C pm=I*(m*T*length);
                        C rt=(r*dr*T)*gc+div*x, ft=(r*dr*T)*gs+div*y;
                        C zt=(r*dz*T)*G[a]+div*w;
                        C rp=(-r*length*T)*gs+pm*x, fp=(r*length*T)*gc+pm*y;
                        C zp=pm*w;
                        C *q=base+h;
                        q[0]+=phase[b]*(c*rt-s*ft);
                        q[stride]+=phase[b]*(s*rt+c*ft);
                        q[2*stride]+=phase[b]*zt;
                        q[N]+=phase[b]*(c*rp-s*fp);
                        q[stride+N]+=phase[b]*(s*rp+c*fp);
                        q[2*stride+N]+=phase[b]*zp;
                    }
                }
            }
        }
    }
}
