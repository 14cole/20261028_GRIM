/* bounds.c: exact-size heap buffers around the three new exports, built with address and undefined-behaviour sanitizers.
   cc -g -O1 -fsanitize=address,undefined -fno-sanitize-recover=undefined -ffp-contract=off bounds.c near.c -lm */
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <math.h>
int ghost_wave_recur(int,int,int,int,const void*,void*,void*,void*,int);
int ghost_wave_moments(int,int,int,const void*,const void*,const int64_t*,const double*,void*,void*,int);
int ghost_poly_shared(int,int,double,double,int,int,int,const double*,const double*,const double*,const double*,const double*,const double*,void*);
static double *D(size_t n){double*p=malloc(n*sizeof*p);for(size_t i=0;i<n;i++)p[i]=.01+(i*37%89)/100.;return p;}
int main(void){
    int runs=0,bad=0;
    for(int fused=0;fused<2;fused++) for(int size=1;size<=67;size+=11) for(int m=1;m<=130;m+=43) for(int hi=m+1;hi<=m+90;hi+=17){
        double*q=D(2*size),*a=D(2*size),*b=D(2*size),*o=D(2*(size_t)size*(m+1));int top=hi;
        while(top){int lo=(top/64)*64;if(lo<1)lo=1;bad+=ghost_wave_recur(size,m,top,lo,q,a,b,o,fused)!=0;top=lo-1;}
        free(q);free(a);free(b);free(o);runs++;}
    for(int fused=0;fused<2;fused++) for(int n=1;n<8;n+=3) for(int e=1;e<40;e+=9) for(int m=1;m<140;m+=27){
        double*z=D(16*n),*y=D(16*(size_t)n*m),*w=D(8*e),*p=D(2*(size_t)e*m),*r=D(2*(size_t)e*m);int64_t*x=malloc(e*sizeof*x);
        for(int i=0;i<e;i++)x[i]=i%n;x[e-1]=n-1;bad+=ghost_wave_moments(n,e,m,z,y,x,w,p,r,fused)!=0;
        x[0]=n;bad+=ghost_wave_moments(n,e,m,z,y,x,w,p,r,fused)==0;x[0]=INT64_MIN;bad+=ghost_wave_moments(n,e,m,z,y,x,w,p,r,fused)==0;
        x[0]=INT64_MAX;bad+=ghost_wave_moments(n,e,m,z,y,x,w,p,r,fused)==0;free(z);free(y);free(w);free(p);free(r);free(x);runs++;}
    for(int n=1;n<20;n+=6) for(int order=2;order<=64;order+=(order<8?1:14)) for(int f=0;f<8;f++){
        double*t=D(order),*w=D(order),*a=D(2*n),*b=D(2*n),*nn=D(2*n),*s=D(n),*o=D(64*(size_t)n);for(int i=0;i<order;i++)t[i]=(i+.5)/order;
        for(int i=0;i<n;i++){a[2*i]=.5;a[2*i+1]=.1;b[2*i]=-.4;b[2*i+1]=.3;}
        bad+=ghost_poly_shared(n,order,.7,-.2,f&1,f&2,f&4,t,w,a,b,nn,s,o)!=0;bad+=ghost_poly_shared(n,order,9.,0,f&1,f&2,f&4,t,w,a,b,nn,s,o)!=2;
        t[0]=0;bad+=ghost_poly_shared(n,order,.7,-.2,0,0,0,t,w,a,b,nn,s,o)!=1;t[0]=.5/order;a[0]=NAN;bad+=ghost_poly_shared(n,order,.7,-.2,0,0,0,t,w,a,b,nn,s,o)==0;
        free(t);free(w);free(a);free(b);free(nn);free(s);free(o);runs++;}
    double x[4]={0};bad+=ghost_poly_shared(1,65,1,0,0,0,0,x,x,x,x,x,x,x)!=1;bad+=ghost_poly_shared(1,1,1,0,0,0,0,x,x,x,x,x,x,x)!=1;bad+=ghost_poly_shared(1,2,NAN,0,0,0,0,x,x,x,x,x,x,x)!=1;
    bad+=ghost_wave_recur(1,1,65536,1,x,x,x,x,0)!=1;bad+=ghost_wave_recur(0,1,2,1,x,x,x,x,0)!=1;
    printf("calls grouped in %d layouts, unexpected results %d\n",runs,bad);return bad!=0;}
