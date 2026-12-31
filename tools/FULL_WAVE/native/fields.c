/* Galerkin surface integral kernel. One owner for every destination row.
   Scalar potentials exclude 1/(4 pi); all surface quadrature uses averages. */
#include "vector.h"
#include <complex.h>
#include <stdlib.h>
#include <string.h>
#define PI 3.14159265358979323846264338327950288
#define FOURPI (4.*PI)
typedef double _Complex z;
typedef struct { z x,y,zv; } cv;
static inline cv cmul(vec a,z s){return (cv){s*a.x,s*a.y,s*a.z};}
static inline cv cscale(cv a,z w){return (cv){a.x*w,a.y*w,a.zv*w};}
static inline cv scale(cv a,double w){return (cv){a.x*w,a.y*w,a.zv*w};}
static inline cv plus(cv a,cv b){return (cv){a.x+b.x,a.y+b.y,a.zv+b.zv};}
static inline z inner(vec a,cv b){return a.x*b.x+a.y*b.y+a.z*b.zv;}
static inline cv outer(vec a,cv b){
    return (cv){a.y*b.zv-a.z*b.y,a.z*b.x-a.x*b.zv,a.x*b.y-a.y*b.x};
}

typedef struct {
    vec c,n,r[3],side[3],out[3];
    double l[3],area,h,variance;
} Panel;

static Panel panel(const vec *t){
    Panel p;
    p.c=mul(add(add(t[0],t[1]),t[2]),1./3);
    vec normal=cross(sub(t[1],t[0]),sub(t[2],t[0]));
    p.area=.5*len(normal);
    p.n=mul(normal,.5/p.area);
    p.h=p.variance=0.;
    for(int i=0;i<3;i++){
        p.r[i]=sub(p.c,t[i]);
        p.variance+=sq(p.r[i])/12.;
        vec e=sub(t[(i+1)%3],t[i]);
        p.l[i]=len(e);
        p.h=max_d(p.h,p.l[i]);
        p.side[i]=mul(e,1./p.l[i]);
        p.out[i]=cross(p.side[i],p.n);
    }
    return p;
}

static inline double gram(const Panel *p,int i,int j){
    return .25*(dot(p->r[i],p->r[j])+p->variance)/p->area;
}

typedef struct { int n; const double *data; } Rule;
static inline vec point(const Panel *p,const double *w){
    return mul(add(mul(p->r[0],w[0]-w[2]),mul(p->r[1],w[1]-w[2])),-1.);
}

typedef struct {
    z k,eps,mu;
    z electric,scalar,magnetic,dual;
    double k0,share,ak;
    int both, high, fast, split;
    Rule far,mid,near,self;
} Params;

static inline z wave(z k,double r){
    double angle=creal(k)*r;
    z phase=cos(angle)-I*sin(angle);
    return cimag(k)==0?phase:phase*exp(cimag(k)*r);
}

typedef struct {z s; cv v,g;} Potential;

/* R^p surface moments reduced to edge integrals, including the exact
   static singularity. Work in panel-size units to keep powers in range. */
static Potential near_field(const Panel *b,vec delta,const Params *op,int gradient){
    double inv=1./b->h;
    vec r[3];
    double d[3],a[3],u[3],v[3],perp2[3],line[2][3],power[3];
    double height=dot(delta,b->n)*inv;
    if(fabs(height)<1.e-14)height=0.;
    double h2=height*height;
    double area=b->area*inv*inv;
    double rmax=0.;
    for(int i=0;i<3;i++){
        r[i]=mul(add(delta,b->r[i]),-inv);
        a[i]=len(r[i]);
        rmax=max_d(rmax,a[i]);
        d[i]=dot(r[i],b->out[i]);
        u[i]=dot(r[i],b->side[i]);
        v[i]=u[i]+b->l[i]*inv;
        perp2[i]=h2+d[i]*d[i];
        double w=sqrt(max_d(perp2[i],1.e-60));
        line[1][i]=asinh(v[i]/w)-asinh(u[i]/w);
        line[0][i]=b->l[i]*inv;
        power[i]=a[i];
    }
    double den=a[0]*a[1]*a[2]+dot(r[0],r[1])*a[2]+dot(r[1],r[2])*a[0]+dot(r[2],r[0])*a[1];
    double omega=height==0.?0.:2.*atan2(2.*area*fabs(height),den);
    double moment[2]={area,-fabs(height)*omega};
    for(int j=0;j<3;j++)moment[1]+=d[j]*line[1][j];
    z s=0.,normal=0.,edges[3]={0},first[3]={0};
    z fact=1.;
    double kr=op->ak*rmax*b->h;
    int end=(op->high?15:11)+(int)(3.0*min_d(kr,10.));
    for(int m=-1;m<end;m++){
        int bit=(m+2)&1;
        double *l=line[bit];
        double hterm=m==-1?(height<0?omega:-omega):height*m*moment[bit];
        if(m>=1){
            double boundary=d[0]*l[0]+d[1]*l[1]+d[2]*l[2];
            moment[bit]=(boundary+height*hterm)/(m+2);
        }
        s+=fact*moment[bit];
        if(gradient)normal+=fact*hterm;
        for(int i=0;i<3;i++){
            if(gradient)edges[i]-=fact*l[i];
            l[i]=(v[i]*power[(i+1)%3]-u[i]*power[i]+(m+2)*perp2[i]*l[i])/(m+3);
            first[i]+=fact*(l[i]/(m+2));
        }
        for(int i=0;i<3;i++)power[i]*=a[i];
        fact*=(-I*op->k*b->h)/(m+2);
    }
    Potential f={s*inv/area,{0,0,0},{0,0,0}};
    f.v=cmul(sub(delta,mul(b->n,height*b->h)),f.s);
    if(gradient)f.g=cmul(b->n,normal/b->area);
    for(int i=0;i<3;i++){
        f.v=plus(f.v,cmul(b->out[i],first[i]/area));
        if(gradient)f.g=plus(f.g,cmul(b->out[i],edges[i]/b->area));
    }
    return f;
}

static inline Potential regular(const Panel *b,vec delta,const Params *op,Rule rule,int gradient){
    Potential f={0};
    for(int j=0;j<rule.n;j++){
        const double *w=rule.data+4*j;
        vec v=point(b,w);
        vec d=sub(delta,v);
        double rr=sq(d),r=sqrt(rr);
        z g=wave(op->k,r)*(w[3]/r);
        f.s+=g;
        f.v=plus(f.v,cmul(v,g));
        if(gradient)f.g=plus(f.g,cmul(d,(-1.-I*op->k*r)*g/rr));
    }
    return f;
}

typedef struct {
    z s,w,curl;
    cv u,v,g,h,j;
} Moments;

/* The common three by three air rule. Evaluate the nine spherical
   waves in pairs. The folded angle is at most pi/2. Cosine through
   degree 18 and sine through degree 17 keep truncation below 5e-14.
   x86-64 SSE2 is sufficient. No contraction or unsafe math. */
#include <emmintrin.h>
static inline void wave_pair(__m128d angle,__m128d *cs,__m128d *sn){
#define V(a) _mm_set1_pd(a)
    __m128d n=(angle*V(1./(2.*PI))+V(0x1.8p52))-V(0x1.8p52);
    __m128d a=(angle-n*V(2.*PI))-n*V(2.4492935982947064e-16);
    __m128d mask=V(-0.);
    __m128d x=_mm_andnot_pd(mask,a);
    __m128d t=_mm_min_pd(x,V(PI)-x);
    __m128d z=t*t;
    __m128d s=V(1./355687428096000.);
    __m128d c=V(-1./6402373705728000.);
    s=V(-1./1307674368000.)+z*s; c=V(1./20922789888000.)+z*c;
    s=V(1./6227020800.)+z*s; c=V(-1./87178291200.)+z*c;
    s=V(-1./39916800.)+z*s; c=V(1./479001600.)+z*c;
    s=V(1./362880.)+z*s; c=V(-1./3628800.)+z*c;
    s=V(-1./5040.)+z*s; c=V(1./40320.)+z*c;
    s=V(1./120.)+z*s; c=V(-1./720.)+z*c;
    s=V(-1./6.)+z*s; c=V(1./24.)+z*c;
    s=t+z*t*s; c=V(1.)+z*(V(-.5)+z*c);
    *sn=_mm_xor_pd(s,_mm_and_pd(mask,a));
    *cs=_mm_xor_pd(c,_mm_and_pd(mask,_mm_cmpgt_pd(x,V(PI*.5))));
#undef V
}
/* exp(Im(k) R) for a passive medium. Subtract an integral multiple
   of log(2), evaluate the Taylor polynomial on [-log(2)/2,log(2)/2]
   and restore the binary exponent. The neglected tail is below
   7e-18. Discard factors smaller than exp(-708). */
static inline __m128d decay(__m128d x){
#define V(a) _mm_set1_pd(a)
    __m128d keep=_mm_cmpge_pd(x,V(-708.));
    x=_mm_max_pd(x,V(-708.));
    __m128d n=(x*V(1.44269504088896340736)+V(0x1.8p52))-V(0x1.8p52);
    __m128d r=(x-n*V(0.69314718036912381649))-n*V(1.90821492927058781614e-10);
    __m128i e=_mm_cvttpd_epi32(n+V(1023.));
    __m128d f=_mm_castsi128_pd(_mm_slli_epi64(_mm_unpacklo_epi32(e,_mm_setzero_si128()),52));
    __m128d r2=r*r;
    __m128d a=V(1./479001600.),b=V(1./6227020800.);
    a=V(1./3628800.)+r2*a; b=V(1./39916800.)+r2*b;
    a=V(1./40320.)+r2*a; b=V(1./362880.)+r2*b;
    a=V(1./720.)+r2*a; b=V(1./5040.)+r2*b;
    a=V(1./24.)+r2*a; b=V(1./120.)+r2*b;
    a=V(.5)+r2*a; b=V(1./6.)+r2*b;
    return _mm_and_pd(keep,f*(V(1.)+(r+r2*(a+r*b))));
#undef V
}

/* Even quadrature rules. Reduce the two lanes
   separately before summing. No changes to abscissae or weights. */
static inline double hsum(__m128d x){
    return _mm_cvtsd_f64(_mm_add_sd(x,_mm_unpackhi_pd(x,x)));
}

static inline Potential regular_even(const Panel *b,vec delta,const Params *op,
                                      Rule rule,int gradient,int lossy){
    __m128d zero=_mm_setzero_pd();
    __m128d sx=zero,sy=zero,rx=zero,ry=zero,rz=zero,ix=zero,iy=zero,iz=zero;
    __m128d grx=zero,gry=zero,grz=zero,gix=zero,giy=zero,giz=zero;
    for(int l=0;l<rule.n;l+=2){
        const double *w=rule.data+4*l;
        vec u=point(b,w),v=point(b,w+4);
        __m128d vx=_mm_set_pd(v.x,u.x), vy=_mm_set_pd(v.y,u.y), vz=_mm_set_pd(v.z,u.z);
        __m128d dx=_mm_set1_pd(delta.x)-vx;
        __m128d dy=_mm_set1_pd(delta.y)-vy;
        __m128d dz=_mm_set1_pd(delta.z)-vz;
        __m128d rr=dx*dx+dy*dy+dz*dz,r=_mm_sqrt_pd(rr);
        __m128d phase=_mm_set1_pd(creal(op->k))*r,c,s;
        wave_pair(phase,&c,&s);
        __m128d f=_mm_set_pd(w[7],w[3])/r;
        __m128d damping=_mm_set1_pd(1.);
        if(lossy){
            __m128d arg=_mm_set1_pd(cimag(op->k))*r;
            f*=decay(arg);
            damping-=arg;
        }
        __m128d x=c*f,y=-s*f;
        sx+=x; sy+=y;
        rx+=x*vx; ry+=x*vy; rz+=x*vz;
        ix+=y*vx; iy+=y*vy; iz+=y*vz;
        if(gradient){
            __m128d inv=_mm_set1_pd(-1.)/rr;
            __m128d gx=(damping*x-phase*y)*inv,gy=(damping*y+phase*x)*inv;
            grx+=dx*gx; gry+=dy*gx; grz+=dz*gx;
            gix+=dx*gy; giy+=dy*gy; giz+=dz*gy;
        }
    }
    Potential o={0};
    o.s=hsum(sx)+I*hsum(sy);
    o.v=(cv){hsum(rx)+I*hsum(ix),hsum(ry)+I*hsum(iy),hsum(rz)+I*hsum(iz)};
    if(gradient)
        o.g=(cv){hsum(grx)+I*hsum(gix),hsum(gry)+I*hsum(giy),hsum(grz)+I*hsum(giz)};
    return o;
}

static inline Moments three_by_three(const Panel *a,const Panel *b,const Params *op,
                                     vec diff,int gradient,int lossy){
    Moments m={0};
    double rr[10],re[10],im[10],gr[10],gi[10];
    vec d[9],v[3],u[3];
    for(int j=0;j<3;j++)v[j]=mul(b->r[j],-.5);
    for(int i=0;i<3;i++){
        u[i]=mul(a->r[i],-.5);
        for(int j=0;j<3;j++){
            int q=i*3+j;
            d[q]=sub(add(diff,u[i]),v[j]);
            rr[q]=sq(d[q]);
        }
    }
    rr[9]=1.;
    __m128d k=_mm_set1_pd(creal(op->k));
    for(int q=0;q<10;q+=2){
        __m128d r2=_mm_loadu_pd(rr+q),r=_mm_sqrt_pd(r2);
        __m128d ang=k*r,c,s;
        wave_pair(ang,&c,&s);
        __m128d f=_mm_set1_pd(1./9.)/r;
        __m128d damping=_mm_set1_pd(1.);
        if(lossy){
            __m128d arg=_mm_set1_pd(cimag(op->k))*r;
            f*=decay(arg);
            damping-=arg;
        }
        __m128d x=c*f,y=-s*f;
        _mm_storeu_pd(re+q,x);
        _mm_storeu_pd(im+q,y);
        if(gradient){
            __m128d g=_mm_set1_pd(-1.)/r2;
            _mm_storeu_pd(gr+q,(damping*x-ang*y)*g);
            _mm_storeu_pd(gi+q,(damping*y+ang*x)*g);
        }
    }
    for(int i=0;i<3;i++){
        cv f={0},g={0};
        z s=0.;
        for(int j=0;j<3;j++){
            int q=i*3+j;
            z w=re[q]+I*im[q];
            s+=w;
            f=plus(f,cmul(v[j],w));
            if(gradient)g=plus(g,cmul(d[q],gr[q]+I*gi[q]));
        }
        m.s+=s;
        m.u=plus(m.u,cmul(u[i],s));
        m.v=plus(m.v,f);
        m.w+=inner(u[i],f);
        if(gradient){
            vec test=op->both?u[i]:cross(u[i],a->n);
            cv h=outer(mul(add(diff,u[i]),-1.),g);
            m.g=plus(m.g,g);
            m.h=plus(m.h,h);
            m.j=plus(m.j,outer(test,g));
            m.curl+=inner(test,h);
        }
    }
    return m;
}

static int partition_near(Moments *m,const Panel *a,const Panel *b,const Params *op,
                          vec diff,int gradient);

static inline Moments moments(const Panel *a,const Panel *b,const Params *op,int self){
    vec diff=sub(a->c,b->c);
    double dist2=sq(diff),scale2=max_d(a->h,b->h);
    /* A reflected pair exactly on a rule boundary must select the
       same rule on both sides, despite translated centroid roundoff. */
    scale2*=scale2*(1.+1.e-10);
    int near=self || dist2<(op->high?3.24:1.9)*scale2;
    int gradient=!self && (op->both || op->share>0.);
    if(near && gradient && op->split){
        Moments split;
        if(partition_near(&split,a,b,op,diff,gradient))return split;
    }
    int paired=op->fast && dist2*op->ak*op->ak<1.e12;
    if(paired && op->far.n==3 && dist2>=16.*scale2)
        return cimag(op->k)==0.?three_by_three(a,b,op,diff,gradient,0):
                                three_by_three(a,b,op,diff,gradient,1);
    Rule rule=near?(self?op->self:op->near):
                   (dist2<16.*scale2?op->mid:op->far);
    Moments m={0};
    for(int l=0;l<rule.n;l++){
        const double *w=rule.data+4*l;
        vec u=point(a,w),delta=add(diff,u);
        Potential f=near?near_field(b,delta,op,gradient):
                     (paired && !(rule.n&1))?
                     (cimag(op->k)==0.?regular_even(b,delta,op,rule,gradient,0):
                                       regular_even(b,delta,op,rule,gradient,1)):
                     regular(b,delta,op,rule,gradient);
        z s=f.s*w[3];
        m.s+=s;
        m.u=plus(m.u,cmul(u,s));
        m.v=plus(m.v,scale(f.v,w[3]));
        m.w+=w[3]*inner(u,f.v);
        if(gradient){
            /* grad G is parallel to x-y. Replace y-b_j by x-b_j. */
            vec test=op->both?u:cross(u,a->n);
            cv g=scale(f.g,w[3]);
            cv h=outer(mul(delta,-1.),g);
            m.g=plus(m.g,g);
            m.h=plus(m.h,h);
            m.j=plus(m.j,outer(test,g));
            m.curl+=inner(test,h);
        }
    }
    return m;
}

static inline z potential_entry(const Panel *a,const Panel *b,const Moments *m,int i,int j){
    return .25*(m->w+inner(a->r[i],m->v)+inner(b->r[j],m->u)+dot(a->r[i],b->r[j])*m->s);
}

static inline z curl_entry(vec x,vec y,const Moments *m){
    return .25*(inner(x,m->h)+inner(y,m->j)+m->curl+inner(cross(y,x),m->g));
}

#include "near.h"

/* Transpose, not Hermitian symmetry. The kernel gradient changes sign
   when exchanging the test and source locations. The two cross terms
   of curl_entry are interchanged. Use this only with reciprocal tests. */
static inline Moments mean_pair(Moments m,Moments r,int both){
    m.s=.5*(m.s+r.s);
    m.w=.5*(m.w+r.w);
    m.u=scale(plus(m.u,r.v),.5);
    m.v=scale(plus(m.v,r.u),.5);
    if(both){
        m.g=scale(plus(m.g,scale(r.g,-1.)),.5);
        m.h=scale(plus(m.h,r.j),.5);
        m.j=scale(plus(m.j,r.h),.5);
        m.curl=.5*(m.curl+r.curl);
    }
    return m;
}

/* A real sparse map from half functions to the requested current basis. */
typedef struct {const int *start,*index; const double *value;} Map;
static inline void scatter(z *out,int width,const Map *r,int i,const Map *c,int j,z value){
    for(int a=r->start[i];a<r->start[i+1];a++){
        z *row=out+(size_t)width*r->index[a];
        z v=value*r->value[a];
        for(int b=c->start[j];b<c->start[j+1];b++)row[c->index[b]]+=v*c->value[b];
    }
}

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

/* Simultaneous electric and magnetic currents. The two vector
   potentials use one common Green integral. An interface may carry
   only electric current, or only one tested row may be present. */
static inline void dual_rows(int i,int j,int shift,const Panel *a,const Panel *b,
        const Moments *m,const Map *r,const Map *c,int width,z *out,
        z electric,z scalar,z magnetic,z dual){
    z es=scalar*m->s,ms=dual*m->s;
    for(int l=0;l<3;l++){
        int row=3*i+l;
        int je=r->start[row]!=r->start[row+1];
        int jm=r->start[row+shift]!=r->start[row+shift+1];
        if(!je && !jm)continue;
        vec x=a->r[l];
        z constant=m->w+inner(x,m->v);
        cv linear=plus(m->u,cmul(x,m->s));
        z curl=m->curl+inner(x,m->h);
        cv rot=plus(m->j,outer(x,m->g));
        for(int h=0;h<3;h++){
            int col=3*j+h;
            int ce=c->start[col]!=c->start[col+1];
            int cm=c->start[col+shift]!=c->start[col+shift+1];
            if((je && ce) || (jm && cm)){
                z value=.25*(constant+inner(b->r[h],linear));
                if(je && ce)scatter(out,width,r,row,c,col,electric*value+es);
                if(jm && cm)scatter(out,width,r,row+shift,c,col+shift,-(magnetic*value+ms));
            }
            if((je && cm) || (jm && ce)){
                z k=(.25/FOURPI)*(curl+inner(b->r[h],rot));
                if(je && cm)scatter(out,width,r,row,c,col+shift,k);
                if(jm && ce)scatter(out,width,r,row+shift,c,col,k);
            }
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
#define BATCH group4
#define LANES 4
#define ISA "avx2,fma"
#define VSQRT _mm256_sqrt_pd
#define VMIN _mm256_min_pd
#define VFMA _mm256_fmadd_pd
#define SET1 _mm256_set1_pd
#include "batch.h"

#define BATCH group8
#define LANES 8
#define ISA "avx512f,evex512,avx2,fma"
#define VSQRT _mm512_sqrt_pd
#define VMIN _mm512_min_pd
#define VFMA _mm512_fmadd_pd
#define SET1 _mm512_set1_pd
#include "batch.h"

#define DAMPED
#define BATCH damped4
#define LANES 4
#define ISA "avx2,fma"
#define VSQRT _mm256_sqrt_pd
#define VMIN _mm256_min_pd
#define VFMA _mm256_fmadd_pd
#define SET1 _mm256_set1_pd
#include "batch.h"

#define BATCH damped8
#define LANES 8
#define ISA "avx512f,evex512,avx2,fma"
#define VSQRT _mm512_sqrt_pd
#define VMIN _mm512_min_pd
#define VFMA _mm512_fmadd_pd
#define SET1 _mm512_set1_pd
#include "batch.h"
#undef DAMPED

API int fw_assemble(int nt,const vec *t,int nr,const int *rows,int nc,const int *cols,
                    const Map *r,const Map *c,int width,z *out,const double *par,
                    const Rule *rules,const double *sheet,const volatile int *stop,const Panel *cache,
                    double *control){
    Params op={0};
    op.k0=par[0]; op.k=par[1]+I*par[2];
    op.eps=par[3]+I*par[4]; op.mu=par[5]+I*par[6];
    op.share=par[7]; op.high=(int)par[8]; op.both=(int)par[9];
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
    int lanes=(par[11]>=3. && op.far.n==3 && (op.both || affine) && cimag(op.k)<=0.)?fw_lanes():2;
    if(lanes==8 && par[11]<4.)lanes=4;
    for(int lo=0;lo<nc;lo+=tile){
      int end=lo+tile<nc?lo+tile:nc;
      for(int ii=0;ii<nr;ii++){
        int i=rows[ii];
        const Panel *a=cache+i;
        for(int jj=lo;jj<end;jj++){
            if(((jj-lo)&255)<8 && *stop){free(temporary);return 1;}
            if(lanes==8 && jj+8<=end &&
               (damped?damped8:group8)(i,cols+jj,cache,&op,r,c,width,out,3*nt)){
                jj+=7;continue;
            }
            if(lanes==4 && jj+4<=end &&
               (damped?damped4:group4)(i,cols+jj,cache,&op,r,c,width,out,3*nt)){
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
                            e+=mass*(weight*impedance);
                            d+=mass/(zi+impedance);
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
