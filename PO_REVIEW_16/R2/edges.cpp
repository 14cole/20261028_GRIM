// Same common-edge sectors as pairs.cpp. Accumulate radial moments first.
#include "pairs.cpp"

extern "C" void edgeblock(const P *a,const P *b,double k,const double *x,const double *w,int n,
                           const double *r,const double *v,int m,C *out){
    P edge=a[1]-a[0],center=a[0]+edge*.5;
    double variance=dot(edge,edge)/12.;
    for(int j=0;j<n;j++) for(int s=0;s<n;s++)
        for(int large=0;large<2;large++) for(int left=0;left<2;left++){
            double u=large?1.:x[j],h=large?x[j]:1.;
            P d=edge*(u*x[s]);
            P X=left ? d+(a[2]-a[0])*(u*(1-x[s])) : (a[2]-a[0])*h;
            P Y=left ? (b[2]-b[0])*h : d+(b[2]-b[0])*(u*(1-x[s]));
            double R=std::sqrt(dot(X-Y,X-Y));
            double scale=u*w[j]*w[s]/(3.14159265358979323846*R);
            C m0{},m1{},m2{};
            for(int i=0;i<m;i++){
                double g=scale*v[i]*r[i]*(1-r[i]),z=k*R*r[i];
                C f={g*std::cos(z),-g*std::sin(z)};
                m0+=f;m1+=f*r[i];m2+=f*(r[i]*r[i]);
            }
            X=X-edge*.5;Y=Y-edge*.5;
            C q=(dot(X,Y)+variance)*.25*m2;
            for(int i=0;i<3;i++)for(int l=0;l<3;l++){
                P u0=center-a[i],v0=center-b[l];
                double c0=.25*(dot(u0,v0)+variance)-1./(k*k);
                double c1=.25*(dot(u0,Y)+dot(v0,X)-2*variance);
                out[i*3+l]+=m0*c0+m1*c1+q;
            }
        }
}
