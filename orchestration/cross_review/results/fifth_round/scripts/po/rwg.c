#include <math.h>
#include <complex.h>
#undef I
#include <stdlib.h>
#include <string.h>
#include <omp.h>
typedef double complex cd;
/* quadrature degree 3 (4 or 6 pts deg 4) and degree 5 (7) */
static const double B6[6][3]={{.108103018168070,.445948490915965,.445948490915965},{.445948490915965,.108103018168070,.445948490915965},{.445948490915965,.445948490915965,.108103018168070},{.816847572980459,.091576213509771,.091576213509771},{.091576213509771,.816847572980459,.091576213509771},{.091576213509771,.091576213509771,.816847572980459}};
static const double W6[6]={.223381589678011,.223381589678011,.223381589678011,.109951743655322,.109951743655322,.109951743655322};
static const double B3[3][3]={{2./3,1./6,1./6},{1./6,2./3,1./6},{1./6,1./6,2./3}};
static const double W3[3]={1./3,1./3,1./3};
static double dot(const double*a,const double*b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static void cross(const double*a,const double*b,double*c){c[0]=a[1]*b[2]-a[2]*b[1];c[1]=a[2]*b[0]-a[0]*b[2];c[2]=a[0]*b[1]-a[1]*b[0];}
/* static integrals over triangle t (3x3), unit normal n: s=int 1/R, v=int r'/R */
static void stat(const double*p,const double*t,const double*n,double*s,double*v){
  double d0[3]={p[0]-t[0],p[1]-t[1],p[2]-t[2]}; double h=dot(d0,n); double f[3]={p[0]-h*n[0],p[1]-h*n[1],p[2]-h*n[2]};
  double sc=0,ve[3]={0,0,0}; double ah=fabs(h);
  for(int a=0;a<3;a++){ const double*A=t+3*a,*B=t+3*((a+1)%3); double l[3]={B[0]-A[0],B[1]-A[1],B[2]-A[2]}; double L=sqrt(dot(l,l)); for(int i=0;i<3;i++)l[i]/=L;
    double o[3]; cross(l,n,o); double af[3]={A[0]-f[0],A[1]-f[1],A[2]-f[2]},bf[3]={B[0]-f[0],B[1]-f[1],B[2]-f[2]};
    double lo=dot(af,l),hi=dot(bf,l),p0=dot(af,o); double r2=p0*p0+h*h; double rl=sqrt(lo*lo+r2),rh=sqrt(hi*hi+r2); double F,be;
    if(r2<1e-24*L*L){ F=0;be=0; }
    else { if(hi<0&&lo<0) F=log((rl-lo)/(rh-hi)); else F=log((rh+hi)/(rl+lo)); be=atan2(p0*hi,r2+ah*rh)-atan2(p0*lo,r2+ah*rl); }
    sc+=p0*F-ah*be; double q=.5*(r2*F+hi*rh-lo*rl); for(int i=0;i<3;i++) ve[i]+=o[i]*q; }
  *s=sc; for(int i=0;i<3;i++) v[i]=ve[i]+f[i]*sc;
}
/* U[N*N]: contributions of pairs p<=q (diag half); edges: loc[M*3] global index, sg[M*3] signed length */
void fill(long M,const double*tri,const long*loc,const double*sg,long N,double k,cd*U,int threads){
  double*nn=malloc(sizeof(double)*3*M),*ar=malloc(sizeof(double)*M),*cc=malloc(sizeof(double)*3*M),*sz=malloc(sizeof(double)*M),*q6=malloc(sizeof(double)*18*M),*q3=malloc(sizeof(double)*9*M);
  for(long m=0;m<M;m++){ const double*t=tri+9*m; double a[3],b[3]; for(int i=0;i<3;i++){a[i]=t[3+i]-t[i];b[i]=t[6+i]-t[i];cc[3*m+i]=(t[i]+t[3+i]+t[6+i])/3;} cross(a,b,nn+3*m); double l=sqrt(dot(nn+3*m,nn+3*m)); ar[m]=.5*l; for(int i=0;i<3;i++)nn[3*m+i]/=l;
    double r=0; for(int c=0;c<3;c++){ double d=0; for(int i=0;i<3;i++){double e=t[3*c+i]-cc[3*m+i]; d+=e*e;} if(d>r)r=d;} sz[m]=sqrt(r);
    for(int g=0;g<6;g++)for(int i=0;i<3;i++) q6[18*m+3*g+i]=B6[g][0]*t[i]+B6[g][1]*t[3+i]+B6[g][2]*t[6+i];
    for(int g=0;g<3;g++)for(int i=0;i<3;i++) q3[9*m+3*g+i]=B3[g][0]*t[i]+B3[g][1]*t[3+i]+B3[g][2]*t[6+i]; }
  omp_lock_t*lk=malloc(sizeof(omp_lock_t)*N); for(long i=0;i<N;i++)omp_init_lock(lk+i);
  #pragma omp parallel num_threads(threads)
  { cd*row=malloc(sizeof(cd)*3*N);
  #pragma omp for schedule(dynamic,8)
  for(long p=0;p<M;p++){ memset(row,0,sizeof(cd)*3*N); const double*tp=tri+9*p;
    for(long q=p;q<M;q++){ const double*tq=tri+9*q; double d[3]={cc[3*p]-cc[3*q],cc[3*p+1]-cc[3*q+1],cc[3*p+2]-cc[3*q+2]}; double D=sqrt(dot(d,d)),S=sz[p]+sz[q];
      /* I = int int G, Ip[3]= int int r G, Iq[3]= int int r' G, Ipq = int int r.r' G ; G without 4pi, normalised by areas */
      cd I=0,Ip[3]={0,0,0},Iq[3]={0,0,0},Ipq=0;
      if(D>2.0*S){ const int far=D>5*S; const int np=far?3:6; const double*Qp=far?q3+9*p:q6+18*p,*Qq=far?q3+9*q:q6+18*q; const double*W=far?W3:W6;
        for(int a=0;a<np;a++){ const double*x=Qp+3*a; for(int b=0;b<np;b++){ const double*y=Qq+3*b; double e0=x[0]-y[0],e1=x[1]-y[1],e2=x[2]-y[2]; double R=sqrt(e0*e0+e1*e1+e2*e2); double w=W[a]*W[b]/R; cd g=w*cos(k*R)-1i*w*sin(k*R); I+=g; for(int i=0;i<3;i++){Ip[i]+=g*x[i];Iq[i]+=g*y[i];} Ipq+=g*dot(x,y);} }
      } else { /* outer triangle split; inner static analytic + smooth part */
        int sub= D<1.2*S? 4:2; double n2=sub*sub; const double*Qq=q6+18*q;
        for(int u=0;u<sub;u++)for(int v=0;v<2*(sub-u)-1;v++){ /* small triangle */
          double c[3][3]; int vv=v/2; if(v%2==0){ double b0[3][2]={{u,vv},{u+1,vv},{u,vv+1}}; for(int z=0;z<3;z++){c[z][1]=b0[z][0]/sub;c[z][2]=b0[z][1]/sub;c[z][0]=1-c[z][1]-c[z][2];} } else { double b0[3][2]={{u+1,vv},{u+1,vv+1},{u,vv+1}}; for(int z=0;z<3;z++){c[z][1]=b0[z][0]/sub;c[z][2]=b0[z][1]/sub;c[z][0]=1-c[z][1]-c[z][2];} }
          for(int a=0;a<6;a++){ double l[3]={0,0,0}; for(int z=0;z<3;z++)for(int j=0;j<3;j++) l[j]+=B6[a][z]*c[z][j]; double x[3]; for(int i=0;i<3;i++) x[i]=l[0]*tp[i]+l[1]*tp[3+i]+l[2]*tp[6+i]; double wa=W6[a]/n2;
            double s,ve[3]; stat(x,tq,nn+3*q,&s,ve); cd g0=s/ar[q],g1[3]={ve[0]/ar[q],ve[1]/ar[q],ve[2]/ar[q]};
            for(int b=0;b<6;b++){ const double*y=Qq+3*b; double e0=x[0]-y[0],e1=x[1]-y[1],e2=x[2]-y[2]; double R=sqrt(e0*e0+e1*e1+e2*e2); double kr=k*R; cd g= kr<1e-6? -1i*k : ((cos(kr)-1)-1i*sin(kr))/R; g*=W6[b]; g0+=g; for(int i=0;i<3;i++) g1[i]+=g*y[i]; }
            I+=wa*g0; for(int i=0;i<3;i++){Ip[i]+=wa*g0*x[i];Iq[i]+=wa*g1[i];} Ipq+=wa*(x[0]*g1[0]+x[1]*g1[1]+x[2]*g1[2]); } } }
      double half=p==q?.5:1.;
      for(int a=0;a<3;a++){ const double*va=tp+3*a; for(int b=0;b<3;b++){ const double*vb=tq+3*b; cd A=Ipq-(va[0]*Iq[0]+va[1]*Iq[1]+va[2]*Iq[2])-(vb[0]*Ip[0]+vb[1]*Ip[1]+vb[2]*Ip[2])+dot(va,vb)*I; row[a*N+loc[3*q+b]]+=half*sg[3*p+a]*sg[3*q+b]*(.25*A-I/(k*k))/(4*M_PI); } } }
    for(int a=0;a<3;a++){ long m=loc[3*p+a]; omp_set_lock(lk+m); cd*u=U+m*N; const cd*r=row+a*N; for(long j=0;j<N;j++) u[j]+=r[j]; omp_unset_lock(lk+m);} }
  free(row); }
  free(nn);free(ar);free(cc);free(sz);free(q6);free(q3);free(lk);
}
