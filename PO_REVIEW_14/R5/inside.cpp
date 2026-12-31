// Preserve the original Piola basis on all four panel sides.
// Integrate the interior electric field in two equivalent forms.
#include "../../PO_REVIEW_9/R1/panels.cpp"
using C=std::complex<double>;
extern "C" void interior(const double *p,const int *ix,int nf,int h,double k,
                         const Vec *probes,int count,int order,int dyadic,C *z){
    auto g=gauss(order);
    for(int f=0;f<nf;f++){
        Face b(p+12*f,ix+4*f);
        for(auto u:g) for(auto v:g){
            auto a=b.at(u.x,v.x,u.w*v.w);
            for(int j=0;j<count;j++){
                Vec d=probes[j]-a.p;
                double rr=d.sq(),R=sqrt(rr),t=k*R;
                C G=std::polar(a.w/(4*pi*R),-t);
                C D=-G*C(1,t)/(t*t);
                C H=-G-3.*D;
                double x[3]={d.x,d.y,d.z};
                for(int s=0;s<4;s++){
                    int edge=b.e[s];
                    if(!edge)continue;
                    double val[3]={a.x[s],a.y[s],a.z[s]};
                    C b0=dyadic?G+D:G;
                    C b1=dyadic?H*((d.x*val[0]+d.y*val[1]+d.z*val[2])/rr):D;
                    C *row=z+3L*j*h+std::abs(edge)-1;
                    double sign=edge>0?1:-1;
                    for(int i=0;i<3;i++)
                        row[i*h]+=sign*(b0*val[i]+b1*x[i]);
                }
            }
        }
    }
}
