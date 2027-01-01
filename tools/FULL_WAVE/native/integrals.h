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
#ifdef FW_CURL_REMAINDER
        /* Exclude R^-1 and the constant in the gradient. Both
           potentials keep every term including the static one. */
        int active=gradient && m>=1;
        if(active)normal+=fact*hterm;
#else
        if(gradient)normal+=fact*hterm;
#endif
        for(int i=0;i<3;i++){
#ifdef FW_CURL_REMAINDER
            if(active)edges[i]-=fact*l[i];
#else
            if(gradient)edges[i]-=fact*l[i];
#endif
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

#ifdef FW_CURL_REMAINDER
/* With x=-ikr, (x-1)exp(x)+1 starts at second order. At |x|<=1/4
   use terms (m-1)x^m/m! through m=13. The scalar and vector
   potentials in the same assembly keep the full outgoing wave. */
static inline z radial_remainder(z x,z g,double wr,double rr){
    if(creal(x)*creal(x)+cimag(x)*cimag(x)>.0625)
        return ((x-1.)*g+wr)/rr;
    z p=12.;
    for(int m=12;m>=2;m--)p=(m-1.)+x*p/(m+1.);
    return (.5*x*x*p)*(wr/rr);
}
#endif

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
#ifdef FW_CURL_REMAINDER
        if(gradient)f.g=plus(f.g,cmul(d,radial_remainder(-I*op->k*r,g,w[3]/r,rr)));
#else
        if(gradient)f.g=plus(f.g,cmul(d,(-1.-I*op->k*r)*g/rr));
#endif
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
