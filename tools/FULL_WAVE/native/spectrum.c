/* Fused symmetric 3-by-3 dyads and signed cross-products on a Fourier grid.
   Entries in each plane are in contiguous order. Both vector triples
   use the same symmetric tensor. Overwrite only after all inputs are read. */
#include "vector.h"

typedef struct {double r,i;} complex_pair;

static inline complex_pair times(complex_pair a,complex_pair b){
    return (complex_pair){a.r*b.r-a.i*b.i,a.r*b.i+a.i*b.r};
}

static inline complex_pair plus(complex_pair x,complex_pair y){
    return (complex_pair){x.r+y.r,x.i+y.i};
}
static inline complex_pair minus(complex_pair x,complex_pair y){
    return (complex_pair){x.r-y.r,x.i-y.i};
}

static inline complex_pair triple(complex_pair a,complex_pair b,complex_pair c,
                                    complex_pair x,complex_pair y,complex_pair z){
    return plus(plus(times(a,x),times(b,y)),times(c,z));
}

/* Reflections in Fourier space apply the same parity as in real
   space. The curl vector is odd in its own coordinate. An off-diagonal
   entry is odd in each of its two coordinates. Traverse the negative
   half of z using decreasing source offsets. Never conjugate. */
static inline complex_pair signed_component(complex_pair a,double sign){
    return (complex_pair){a.r*sign,a.i*sign};
}

static void reflected_line(int64_t n,int64_t m,int64_t base,int64_t source,
                           int start,int stop,int delta,int components,
                           const complex_pair *restrict s,complex_pair *restrict z,
                           double sx,double sy){
    double sz=(double)delta;
    for(int i=start;i<stop;++i,source+=delta){
        int64_t k=base+i;
        complex_pair d0=s[source],d1=s[source+m],d2=s[source+2*m];
        complex_pair d3=signed_component(s[source+3*m],sx*sy);
        complex_pair d4=signed_component(s[source+4*m],sy*sz);
        complex_pair d5=signed_component(s[source+5*m],sz*sx);
        complex_pair a=z[k],b=z[k+n],c=z[k+2*n];
        complex_pair x=triple(d0,d3,d5,a,b,c);
        complex_pair y=triple(d1,d4,d3,b,c,a);
        complex_pair r=triple(d2,d5,d4,c,a,b);
        if(components==6){
            complex_pair p=signed_component(s[source+6*m],sx);
            complex_pair q=signed_component(s[source+7*m],sy);
            complex_pair v=signed_component(s[source+8*m],sz);
            complex_pair d=z[k+3*n],e=z[k+4*n],f=z[k+5*n];
            x=plus(x,minus(times(q,f),times(v,e)));
            y=plus(y,minus(times(v,d),times(p,f)));
            r=plus(r,minus(times(p,e),times(q,d)));
            z[k+3*n]=minus(triple(d0,d3,d5,d,e,f),minus(times(q,c),times(v,b)));
            z[k+4*n]=minus(triple(d1,d4,d3,e,f,d),minus(times(v,a),times(p,c)));
            z[k+5*n]=minus(triple(d2,d5,d4,f,d,e),minus(times(p,b),times(q,a)));
        }
        z[k]=x;
        z[k+n]=y;
        z[k+2*n]=r;
    }
}

static int apply_strip(int cells,int stride,int components,const complex_pair *restrict s,complex_pair *restrict z){
    if(cells<=0||cells>stride||!s||!z||(components!=3&&components!=6))return -1;
    reflected_line(cells,stride,0,0,0,cells,1,components,s,z,1.,1.);
    return 0;
}


API int fw_spectrum(int cells,int components,const complex_pair *s,complex_pair *z){
    return apply_strip(cells,cells,components,s,z);
}

API int fw_octant(int nx,int ny,int nz,int components,const complex_pair *s,complex_pair *z){
    if(nx<=0||ny<=0||nz<=0||!s||!z||(components!=3&&components!=6))return -1;
    if((int64_t)nx*ny>INT32_MAX/nz)return -1;
    int64_t n=(int64_t)nx*ny*nz;
    int ox=nx/2+1,oy=ny/2+1,oz=nz/2+1;
    int64_t m=(int64_t)ox*oy*oz;
    for(int x=0;x<nx;++x){
        int a=x<ox?x:nx-x;
        double sx=x<ox?1.:-1.;
        for(int y=0;y<ny;++y){
            int b=y<oy?y:ny-y;
            double sy=y<oy?1.:-1.;
            int64_t row=((int64_t)x*ny+y)*nz,src=((int64_t)a*oy+b)*oz;
            reflected_line(n,m,row,src,0,oz,1,components,s,z,sx,sy);
            reflected_line(n,m,row,src+nz-oz,oz,nz,-1,components,s,z,sx,sy);
        }
    }
    return 0;
}
