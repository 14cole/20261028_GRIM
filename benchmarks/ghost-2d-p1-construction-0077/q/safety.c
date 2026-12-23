/* Include the production translation unit. Exercise exact-size input buffers,
   crossings, ties, oversize fallbacks and repeated scatter destinations. */
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "far.c"

static void panel(void) {
    double x[14]={0},y[14],n[2]={.3,-.6},m[2]={-.4,.9},w[7],phi[14];
    double c[3][13][4], d[3][14][4]={0}, bounds[4]={.01,1.,2.,5.};
    const uint8_t mask=1;
    for(int a=0;a<3;a++)
      for(int j=0;j<13;j++)
        for(int k=0;k<4;k++) c[a][j][k]=d[a][j][k]=sin(5*a+3*j+k+0.25);
    for(int j=0;j<7;j++){
        w[j]=.1+.01*j; phi[2*j+1]=j/7.;phi[2*j]=1.-j/7.;
        x[2*j]=j*.01;
    }
    for(int u=0;u<800;u++){
        for(int j=0;j<7;j++){
            y[2*j]=.20+(u>>2)*.017+j*.007;
            y[2*j+1]=.01*j;
        }
        double a[3][8]={0},b[3][8]={0};
        int rc=ghost_far_block(1,1,7,2,x,y,w,phi,n,m,&mask,u&1,1,1,(u>>1)&1,2,0,3,bounds,12,&c[0][0][0],a[0],a[1],a[2]);
        int ref=ghost_far_block(1,1,7,2,x,y,w,phi,n,m,&mask,u&1,1,1,(u>>1)&1,2,0,3,bounds,13,&d[0][0][0],b[0],b[1],b[2]);
        assert(!rc && !ref && memcmp(a,b,sizeof a)==0);
    }
}
static void check(int n, int m,int fused,int fs) {
    int64_t rows[m],cols[2*n],map[16];
    double v[4*m*n],s[m*n],wt[32],a[2*13*13]={0},b[2*13*13]={0};
    for(int j=0;j<m;j++)rows[j]=(j*7)%16;
    for(int j=0;j<2*n;j++)cols[j]=(j*3)%16;
    for(int j=0;j<16;j++)map[j]=(j%14)-1;
    for(int j=0;j<32;j++)wt[j]=cos(j+.04);
    for(int j=0;j<m*n;j++)s[j]=cos(j+.8);
    for(int j=0;j<4*m*n;j++)v[j]=sin(j+.6);
    int rs=fs?1:13, cs=fs?13:1;
    int z=ghost_scatter_tile(m,n,2,rows,cols,map,map,16,v,m*n,n,1,1,s,n,1,wt,fused,a,13,13,rs,cs);
    assert(!z);
    int blocked=rs==1 && rows_distinct(m,rows,map);
    #if GHOST_HAVE_FUSED
    if(fused)scatter_fused(m,n,2,rows,cols,map,map,v,m*n,n,1,1,s,n,1,wt,b,rs,cs,blocked);
    else
    #endif
    scatter_plain(m,n,2,rows,cols,map,map,v,m*n,n,1,1,s,n,1,wt,b,rs,cs,blocked);
    assert(memcmp(a,b,sizeof a)==0);
    cols[0]=16;
    assert(ghost_scatter_tile(m,n,2,rows,cols,map,map,16,v,m*n,n,1,1,s,n,1,wt,fused,a,13,13,rs,cs)==1);
    assert(memcmp(a,b,sizeof a)==0);
}
int main(void){
    panel();
    int sizes[]={15,16,17,128,511,512,513};
    int count=0, fuse=0;
    #if GHOST_HAVE_FUSED
    fuse=!!__builtin_cpu_supports("fma");
    #endif
    for(int i=0;i<7;i++)for(int k=0;k<2;k++)for(int f=0;f<=fuse;f++)for(int m=7;m<=20;m++){
        check(sizes[i],m,f,k);
        count++;
    }
    printf("800 panels, %d ordered scatters and %d invalid routes OK\n",count,count);
}
