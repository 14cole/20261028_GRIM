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

static int apply_strip(int cells,int stride,int components,const complex_pair *restrict s,complex_pair *restrict z){
    if(cells<=0||cells>stride||!s||!z||(components!=3&&components!=6))return -1;
    int64_t n=cells,j=stride;
    for(int64_t k=0;k<n;++k){
        complex_pair s0=s[k],s1=s[k+j],s2=s[k+2*j],s3=s[k+3*j],s4=s[k+4*j],s5=s[k+5*j];
        complex_pair a=z[k],b=z[k+n],c=z[k+2*n];
        complex_pair x=triple(s0,s3,s5,a,b,c);
        complex_pair y=triple(s1,s4,s3,b,c,a);
        complex_pair r=triple(s2,s5,s4,c,a,b);
        if(components==6){
            complex_pair p=s[k+6*j],q=s[k+7*j],v=s[k+8*j];
            complex_pair d=z[k+3*n],e=z[k+4*n],f=z[k+5*n];
            x=plus(x,minus(times(q,f),times(v,e)));
            y=plus(y,minus(times(v,d),times(p,f)));
            r=plus(r,minus(times(p,e),times(q,d)));
            z[k+3*n]=minus(triple(s0,s3,s5,d,e,f),minus(times(q,c),times(v,b)));
            z[k+4*n]=minus(triple(s1,s4,s3,e,f,d),minus(times(v,a),times(p,c)));
            z[k+5*n]=minus(triple(s2,s5,s4,f,d,e),minus(times(p,b),times(q,a)));
        }
        z[k]=x;
        z[k+n]=y;
        z[k+2*n]=r;
    }
    return 0;
}


API int fw_spectrum(int cells,int components,const complex_pair *s,complex_pair *z){
    return apply_strip(cells,cells,components,s,z);
}
