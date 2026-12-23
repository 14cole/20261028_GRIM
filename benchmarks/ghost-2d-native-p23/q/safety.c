/* Native memory-safety smoke test. Compile this one translation unit under
   AddressSanitizer and UBSan with -I pointing to the candidate native source. */
#include <assert.h>
#include <stdio.h>
#include "near.c"

int main(void) {
    enum { points=24, orders=320, entries=9 };
    cplx q[points],after[points],now[points],y[orders*points];
    cplx gp[orders*entries],gm[orders*entries];
    int64_t ix[entries];
    double w[entries*8];
    for(int j=0;j<entries;j++) ix[j]=j%3;
    for(int j=0;j<entries*8;j++) w[j]=j/8.;
    for(int f=0;f<=1;f++){
        if(f && !__builtin_cpu_supports("fma")) continue;
        for(int j=0;j<points;j++){
            after[j]=creal_(0);now[j]=creal_(1);q[j]=creal_(-.25);
        }
        assert(!ghost_wave_recur(points,orders-1,350,1,q,after,now,y,f));
        for(int k=1;k<=orders;k++){
            assert(!ghost_wave_moments(points/8,entries,k,q,y,ix,w,gp,gm,f));
            assert(isfinite(gp[entries*k-1].re) && isfinite(gm[entries*k-1].im));
        }
        ix[entries-1]=points/8;
        assert(ghost_wave_moments(points/8,entries,orders,q,y,ix,w,gp,gm,f));
        ix[entries-1]=2;
    }
    double t[64],wg[64],x[2]={.7,0.},b[2]={-.1,.1},n[2]={0.,1.},s=.1;
    Z result[32];
    for(int i=0;i<64;i++){t[i]=(i+.5)/64.;wg[i]=1./64.;}
    for(int o=2;o<=64;o++) for(int bits=0;bits<8;bits++){
        assert(!ghost_poly_shared(1,o,1.,-.3,bits&1,bits&2,bits&4,t,wg,x,b,n,&s,result));
        assert(isfinite(cabs(result[31])));
    }
    assert(ghost_poly_shared(1,65,1.,0.,0,0,0,t,wg,x,b,n,&s,result));
    assert(ghost_poly_shared(1,16,30.,0.,0,0,0,t,wg,x,b,n,&s,result));
    puts("native bounds probes passed");
    return 0;
}
