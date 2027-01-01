#include "integrals.h"

/* The same immutable descriptors can serve every worker and row slab.
   A zero-count call queries the native size without duplicating the ABI. */
API int fw_panels(int nt,const vec *t,Panel *out){
    for(int i=0;i<nt;i++)out[i]=panel(t+3*i);
    return (int)sizeof(Panel);
}

/* For fixed test half the dependence on the opposite source vertex is
   affine. Form constant and linear coefficients once, then scatter the
   three entries. The scalar potential needs no vertex information. */
static inline void air_rows(int i,int j,const Panel *a,const Panel *b,const Moments *m,
        const Map *r,const Map *c,int width,z *out,const double *sheet,
        z electric,z scalar,double rotation,double share){
    for(int l=0;l<3;l++){
        int row=3*i+l;
        if(r->start[row]==r->start[row+1])continue;
        vec x=a->r[l];
        z offset=electric*(m->w+inner(x,m->v))+scalar*m->s;
        cv slope=cscale(plus(m->u,cmul(x,m->s)),electric);
        if(share>0.){
            vec test=cross(x,a->n);
            offset+=rotation*(m->curl+inner(test,m->h));
            slope=plus(slope,scale(plus(m->j,outer(test,m->g)),rotation));
        }
        for(int h=0;h<3;h++){
            z value=offset+inner(b->r[h],slope);
            if(i==j){
                z impedance=sheet==NULL?0.:sheet[2*i]+I*sheet[2*i+1];
                value+=(impedance+.5*share)*gram(a,l,h);
            }
            scatter(out,width,r,row,c,3*j+h,value);
        }
    }
}

#include <cpuid.h>
#include <immintrin.h>
static __attribute__((target("xsave"))) unsigned long long saved_registers(void){
    return _xgetbv(0);
}
/* AVX is safe only if the operating system also saves the required
   register state. Do not assume support from the compilation host. */
API int fw_lanes(void){
    unsigned int a,b,c,d;
    unsigned int need=bit_OSXSAVE|bit_AVX|bit_FMA;
    if(!__get_cpuid(1,&a,&b,&c,&d) || (c&need)!=need)return 2;
    unsigned long long state=saved_registers();
    if((state&6)!=6 || !__get_cpuid_count(7,0,&a,&b,&c,&d) || !(b&bit_AVX2))return 2;
    return ((state&0xe0)==0xe0 && (b&bit_AVX512F))?8:4;
}
#define FOUR group4
#define EIGHT group8
#include "widths.h"
#define DAMPED
#define FOUR damped4
#define EIGHT damped8
#include "widths.h"
#define SIX
#define FOUR fine_damped4
#define EIGHT fine_damped8
#include "widths.h"
#undef DAMPED
#define FOUR fine4
#define EIGHT fine8
#include "widths.h"
#undef SIX

/* The ordinary code for a two-current operator is 1. Use the
   extended code only when the client requests the dual wall. */
API int fw_dual_wall(void){return 2;}

API int fw_assemble(int nt,const vec *t,int nr,const int *rows,int nc,const int *cols,
                    const Map *r,const Map *c,int width,z *out,const double *par,
                    const Rule *rules,const double *sheet,const volatile int *stop,const Panel *cache,
                    double *control){
    Params op={0};
    op.k0=par[0]; op.k=par[1]+I*par[2];
    op.eps=par[3]+I*par[4]; op.mu=par[5]+I*par[6];
    op.share=par[7]; op.high=(int)par[8]; op.both=par[9]!=0.;
    op.ak=cabs(op.k);
    op.split=par[14]!=0.;
    op.far=rules[0]; op.mid=rules[1]; op.near=rules[2]; op.self=rules[3];
    op.fast=par[11]!=0. && (cimag(op.k)==0. || (par[11]>=2. && cimag(op.k)<0.));
    Panel *temporary=NULL;
    if(!cache){
        temporary=malloc((size_t)nt*sizeof(Panel));
        if(!temporary)return -1;
        fw_panels(nt,t,temporary);
        cache=temporary;
    }
    const z electric=I*op.k0*op.mu/FOURPI;
    const z scalar=-I/(op.k0*op.eps*FOURPI);
    const z magnetic=I*op.k0*op.eps/FOURPI;
    const z dual=-I/(op.k0*op.mu*FOURPI);
    const z e0=electric*(.25*(1.-op.share)),s0=scalar*(1.-op.share);
    op.electric=e0; op.scalar=s0;
    op.magnetic=-.25*magnetic; op.dual=-dual;
    const double rot0=-op.share*(.25/FOURPI);
    const int tile=par[12]>0.?(int)par[12]:nc;
    const int affine=!op.both && par[13]!=0.;
    const int reciprocal=par[15]!=0. && op.share==0.;
    const int damped=cimag(op.k)!=0. || cimag(op.eps)!=0. || cimag(op.mu)!=0.;
    const int fine=op.far.n==6;
    int lanes=(par[11]>=3. && (op.far.n==3 || fine) && (op.both || affine) &&
               cimag(op.k)<=0.)?fw_lanes():2;
    typedef int (*Batch)(int,const int *,const Panel *,const Params *,const Map *,
                         const Map *,int,z *,int);
    const Batch use8=fine?(damped?fine_damped8:fine8):(damped?damped8:group8);
    const Batch use4=fine?(damped?fine_damped4:fine4):(damped?damped4:group4);
    if(lanes==8 && par[11]<4.)lanes=4;
    for(int lo=0;lo<nc;lo+=tile){
      int end=lo+tile<nc?lo+tile:nc;
      for(int ii=0;ii<nr;ii++){
        int i=rows[ii];
        const Panel *a=cache+i;
        for(int jj=lo;jj<end;jj++){
            if(((jj-lo)&255)<8 && *stop){free(temporary);return 1;}
            if(lanes==8 && jj+8<=end &&
               use8(i,cols+jj,cache,&op,r,c,width,out,3*nt)){
                jj+=7;continue;
            }
            if(lanes==4 && jj+4<=end &&
               use4(i,cols+jj,cache,&op,r,c,width,out,3*nt)){
                jj+=3;continue;
            }
            int j=cols[jj];
            const Panel *b=cache+j;
            Moments m;
            if(control && sq(sub(a->c,b->c))<=3.240000001*max_d(a->h,b->h)*max_d(a->h,b->h)){
                m=controlled(a,b,&op,i==j,rules+4,control,i,j,stop);
                if(*stop){free(temporary);return 1;}
                if(reciprocal){
                    Moments other=i==j?m:controlled(b,a,&op,0,rules+4,control,j,i,stop);
                    if(*stop){free(temporary);return 1;}
                    m=mean_pair(m,other,op.both);
                }
            }else m=moments(a,b,&op,i==j);
            if(reciprocal && !control && sq(sub(a->c,b->c))<=
                    (op.high?3.240000001:1.900000001)*max_d(a->h,b->h)*max_d(a->h,b->h)){
                Moments other=i==j?m:moments(b,a,&op,0);
                m=mean_pair(m,other,op.both);
            }
            if(affine){
                air_rows(i,j,a,b,&m,r,c,width,out,sheet,e0,s0,rot0,op.share);
                continue;
            }
            if(op.both && par[13]>=2. && i!=j){
                dual_rows(i,j,3*nt,a,b,&m,r,c,width,out,electric,scalar,magnetic,dual);
                continue;
            }
            for(int l=0;l<3;l++){
                int row=3*i+l;
                vec test=op.both?a->r[l]:cross(a->r[l],a->n);
                for(int h=0;h<3;h++){
                    int col=3*j+h;
                    z value=potential_entry(a,b,&m,l,h);
                    z e=electric*value+scalar*m.s;
                    double mass=i==j?gram(a,l,h):0.;
                    z impedance=sheet==NULL?0.:sheet[2*i]+I*sheet[2*i+1];
                    if(op.both){
                        z k=curl_entry(test,b->r[h],&m)/FOURPI;
                        z d=magnetic*value+dual*m.s;
                        z twist=0.;
                        if(i==j && sheet && (creal(impedance)!=0. || cimag(impedance)!=0.)){
                            /* Give the fictitious interior a dissipative load.
                               The exterior relation remains E_t = Z J. */
                            z zi=impedance+par[10]*cabs(impedance);
                            z weight=zi/(zi+impedance);
                            if(par[9]==2.){
                                /* Average the local law with the complemented
                                   wall in the original (J,M) frame. */
                                weight=.5+I*cimag(weight);
                                d+=mass*((1.-weight)/impedance);
                            }else{
                                d+=mass/(zi+impedance);
                            }
                            e+=mass*(weight*impedance);
                            double rot=.25*dot(a->r[l],cross(a->n,a->r[h]))/a->area;
                            twist=(.5-weight)*rot;
                        }
                        scatter(out,width,r,row,c,col,e);
                        scatter(out,width,r,row,c,col+3*nt,k+twist);
                        scatter(out,width,r,row+3*nt,c,col,k-twist);
                        scatter(out,width,r,row+3*nt,c,col+3*nt,-d);
                    }else{
                        z entry=(1.-op.share)*e+mass*impedance;
                        if(op.share>0.)
                            entry+=op.share*(.5*mass-curl_entry(test,b->r[h],&m)/FOURPI);
                        scatter(out,width,r,row,c,col,entry);
                    }
                }
            }
        }
    }
    }
    free(temporary);
    return 0;
}

/* One support integral serves both transmit polarizations, radiation tests
   and the rotated magnetic excitation. Write transposed for unit stride. */
API int fw_waves(int nt,const vec *t,const Map *electric,const Map *magnetic,
                 int n,double k,double share,const Rule *rule,int first,int end,
                 const vec *r,const vec *pol,z *b,z *w,const volatile int *stop){
    for(int i=0;i<nt;i++){
        if((i&31)==0 && *stop)return 1;
        if(electric->start[3*i]==electric->start[3*i+3] &&
           (!magnetic || magnetic->start[3*i]==magnetic->start[3*i+3]))continue;
        Panel p=panel(t+3*i);
        vec points[12];
        if(rule->n>12)return -1;
        for(int l=0;l<rule->n;l++)points[l]=mul(add(p.c,point(&p,rule->data+4*l)),k);
        for(int j=first;j<end;j++){
            z s=0.;
            cv a={0};
            for(int l=0;l<rule->n;l++){
                double phase=dot(points[l],r[j]);
                z f=(cos(phase)+I*sin(phase))*(.5*rule->data[4*l+3]);
                s+=f;
                a=plus(a,cmul(points[l],f));
            }
            a=plus(scale(a,1./k),cmul(p.c,-s));
            for(int q=2*j;q<2*j+2;q++){
                vec e=pol[q],h=cross(e,r[j]);
                vec rotated=add(mul(e,1.-share),mul(cross(p.n,h),share));
                z ebase=inner(e,a),rbase=inner(rotated,a),mbase=inner(h,a);
                size_t offset=(size_t)n*q;
                for(int l=0;l<3;l++){
                    int row=3*i+l;
                    z ev=ebase+dot(p.r[l],e)*s;
                    z rv=rbase+dot(p.r[l],rotated)*s;
                    for(int at=electric->start[row];at<electric->start[row+1];at++){
                        size_t col=offset+electric->index[at];
                        double coeff=electric->value[at];
                        w[col]+=coeff*ev;
                        if(w!=b)b[col]+=coeff*rv;
                    }
                    if(magnetic){
                        z mv=mbase+dot(p.r[l],h)*s;
                        for(int at=magnetic->start[row];at<magnetic->start[row+1];at++){
                            size_t col=offset+magnetic->index[at];
                            double coeff=magnetic->value[at];
                            w[col]-=coeff*mv;
                            if(w!=b)b[col]-=coeff*mv;
                        }
                    }
                }
            }
        }
    }
    return 0;
}

/* Signed real symmetry projection. Each source row has at most one
   destination with unit modulus. Negative destinations encode a sign
   and the positive index is offset by one so zero can mean skip. */
static inline __m128d flip_sign(int negative){
    return _mm_castsi128_pd(_mm_set1_epi64x((int64_t)((uint64_t)negative << 63)));
}
static inline __m128d read_complex(const z *p){
    __m128d value;
    memcpy(&value,p,sizeof(value));
    return value;
}
API int fw_reduce(int first,int end,int width,const z *input,
                  const int *dest,const Map *p,int cols,z *out,const volatile int *stop){
    for(int i=first;i<end;i++){
        if(*stop)return 1;
        int d=dest?dest[i]:i+1;
        if(!d)continue;
        const z *row=input+(size_t)i*width;
        z *target=out+(size_t)(abs(d)-1)*cols;
        memset(target,0,(size_t)cols*sizeof(z));
        for(int j=0;j<width;j++){
            int start=p->start[j];
            if(start!=p->start[j+1]){
                z *value=target+p->index[start];
                __m128d sign=flip_sign((p->value[start]<0.)!=(d<0));
                __m128d v=_mm_xor_pd(sign,read_complex(row+j));
                v=_mm_add_pd(read_complex(value),v);
                memcpy(value,&v,sizeof(v));
            }
        }
    }
    return 0;
}

/* Axially sorted rows have short, near-contiguous groups in each
   orbit. Group the signed source offsets by destination and accumulate
   in their original input order. The high bit gives the column sign. */
static inline __m128d orbit_term(const z *row,int offset){
    return _mm_xor_pd(flip_sign(offset<0),read_complex(row+(offset&INT32_MAX)));
}
/* With unclustered columns the source rows are much larger than the
   destination. Stream active terms and scatter to the smaller row. */
API int fw_forward(int first,int end,int width,const z *input,const int *dest,
                   const int *columns,const int *packed,int count,int cols,z *out,
                   const volatile int *stop){
    for(int i=first;i<end;i++){
        if(*stop)return 1;
        int d=dest?dest[i]:i+1;
        if(!d)continue;
        const z *row=input+(size_t)i*width;
        z *target=out+(size_t)(abs(d)-1)*cols;
        memset(target,0,(size_t)cols*sizeof(z));
        for(int j=0;j<count;j++){
            z *p=target+columns[j];
            __m128d v=_mm_xor_pd(flip_sign(d<0),orbit_term(row,packed[j]));
            v=_mm_add_pd(read_complex(p),v);
            memcpy(p,&v,sizeof(v));
        }
    }
    return 0;
}
API int fw_grouped(int first,int end,int width,const z *input,const int *dest,
                   const int *start,const int *packed,int cols,z *out,const volatile int *stop){
    for(int i=first;i<end;i++){
        if(*stop)return 1;
        int d=dest?dest[i]:i+1;
        if(!d)continue;
        const z *row=input+(size_t)i*width;
        z *target=out+(size_t)(abs(d)-1)*cols;
        for(int j=0;j<cols;j++){
            int a=start[j],b=start[j+1];
            __m128d v=_mm_setzero_pd();
            if(b-a==8){
                for(int k=0;k<8;k++)v=_mm_add_pd(v,orbit_term(row,packed[a+k]));
            }else if(b-a==4){
                for(int k=0;k<4;k++)v=_mm_add_pd(v,orbit_term(row,packed[a+k]));
            }else{
                for(int k=a;k<b;k++)v=_mm_add_pd(v,orbit_term(row,packed[k]));
            }
            v=_mm_xor_pd(flip_sign(d<0),v);
            memcpy(target+j,&v,sizeof(v));
        }
    }
    return 0;
}

/* Electric field in air at off-surface points. The exterior representation
   must cancel the incident field inside a closed equivalent surface. No
   target integration, identity jump or impedance load is used here. */
static inline void scatter_vector(z *dst,int n,const Map *a,int row,cv value,z weight){
    for(int u=a->start[row];u<a->start[row+1];u++){
        z *out=dst+a->index[u];
        z c=weight*a->value[u];
        out[0]+=c*value.x;
        out[n]+=c*value.y;
        out[2*n]+=c*value.zv;
    }
}

API int fw_probe(int nt,const vec *t,const Map *electric,const Map *magnetic,
                 int n,double k,const Rule *rule,int first,int end,const vec *x,
                 z *out,const volatile int *stop){
    Params op={0};
    op.k=op.ak=k;
    op.high=1;
    for(int i=0;i<nt;i++){
        if((i&127)==0 && *stop)return 1;
        if(electric->start[3*i]==electric->start[3*i+3] &&
           (!magnetic || magnetic->start[3*i]==magnetic->start[3*i+3]))continue;
        Panel p=panel(t+3*i);
        for(int j=first;j<end;j++){
            vec delta=sub(x[j],p.c);
            Potential f=sq(delta)<3.24*p.h*p.h ?
                        near_field(&p,delta,&op,1):regular(&p,delta,&op,*rule,1);
            z *dst=out+(size_t)j*3*n;
            for(int l=0;l<3;l++){
                cv a=plus(f.v,cmul(p.r[l],f.s));
                cv e=plus(scale(a,.5*k),scale(f.g,1./k));
                scatter_vector(dst,n,electric,3*i+l,e,-I/FOURPI);
                if(magnetic){
                    cv h=outer(add(delta,p.r[l]),f.g);
                    scatter_vector(dst,n,magnetic,3*i+l,h,.5/FOURPI);
                }
            }
        }
    }
    return 0;
}
