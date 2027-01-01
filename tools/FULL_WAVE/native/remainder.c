/* Low-frequency transmission uses the same Green moments, but a
   separate scalar assembly. Only the curl omits the static kernel.
   Specializing it here keeps the ordinary and SIMD kernels unchanged. */
#define FW_CURL_REMAINDER
#include "integrals.h"

API int fw_remainder(int nt,const vec *t,int nr,const int *rows,int nc,const int *cols,
                     const Map *r,const Map *c,int width,z *out,const double *par,
                     const Rule *rules,const double *sheet,const volatile int *stop,const Panel *cache,
                     double *control){
    if(sheet || par[7]!=0. || par[9]!=1.)return -2;
    Params op={0};
    op.k0=par[0]; op.k=par[1]+I*par[2];
    op.eps=par[3]+I*par[4]; op.mu=par[5]+I*par[6];
    op.high=(int)par[8]; op.both=1;
    op.ak=cabs(op.k); op.split=par[14]!=0.;
    op.far=rules[0]; op.mid=rules[1]; op.near=rules[2]; op.self=rules[3];
    Panel *temporary=NULL;
    if(!cache){
        temporary=malloc((size_t)nt*sizeof(Panel));
        if(!temporary)return -1;
        for(int i=0;i<nt;i++)temporary[i]=panel(t+3*i);
        cache=temporary;
    }
    const z electric=I*op.k0*op.mu/FOURPI;
    const z scalar=-I/(op.k0*op.eps*FOURPI);
    const z magnetic=I*op.k0*op.eps/FOURPI;
    const z dual=-I/(op.k0*op.mu*FOURPI);
    for(int ii=0;ii<nr;ii++){
        int i=rows[ii];
        const Panel *a=cache+i;
        for(int jj=0;jj<nc;jj++){
            if((jj&63)==0 && *stop){free(temporary);return 1;}
            int j=cols[jj];
            const Panel *b=cache+j;
            double h=max_d(a->h,b->h);
            double d2=sq(sub(a->c,b->c));
            int refine=control && d2<=3.240000001*h*h;
            Moments m=refine?controlled(a,b,&op,i==j,rules+4,control,i,j,stop)
                            :moments(a,b,&op,i==j);
            if(par[15]!=0. && (refine || d2<=(op.high?3.240000001:1.900000001)*h*h)){
                Moments other=i==j?m:(refine?controlled(b,a,&op,0,rules+4,control,j,i,stop)
                                             :moments(b,a,&op,0));
                m=mean_pair(m,other,1);
            }
            if(*stop){free(temporary);return 1;}
            dual_rows(i,j,3*nt,a,b,&m,r,c,width,out,electric,scalar,magnetic,dual);
        }
    }
    free(temporary);
    return 0;
}
