/* Surface integral of uniform polarization. Input lengths normalized
   by the maximum width. Integral coefficients omit the 1/(4 pi).
   Preserve translations, reciprocal pair contributions and winding. */
#include "../native/vector.h"

typedef struct {
    vec v[3],edge[3],out[3],center,normal,charge;
    double area,length[3],radius;
    vec low[3],mid[6];
} Patch;
typedef struct { int n; const double *data; } Quadrature;

static inline vec where(const Patch *p,const double *w){
    return add(p->v[0],add(mul(sub(p->v[1],p->v[0]),w[1]),
                           mul(sub(p->v[2],p->v[0]),w[2])));
}

API int mean_faces(int n,const vec *t,Patch *p,const Quadrature *q){
    if(!p)return (int)sizeof(Patch);
    if(q[0].n!=3 || q[1].n!=6)return -1;
    for(int j=0;j<n;j++,t+=3,p++){
        p->center=mul(add(t[0],add(t[1],t[2])),1./3.);
        p->charge=mul(cross(sub(t[1],t[0]),sub(t[2],t[0])),.5);
        p->area=len(p->charge);
        if(!(p->area>0.))return -1;
        p->normal=mul(p->charge,1./p->area);
        p->radius=0.;
        for(int i=0;i<3;i++){
            p->v[i]=t[i];
            vec e=sub(t[(i+1)%3],t[i]);
            double l=len(e);
            p->length[i]=l;
            p->edge[i]=mul(e,1./l);
            p->out[i]=cross(p->edge[i],p->normal);
            p->radius=max_d(p->radius,len(sub(t[i],p->center)));
        }
        for(int i=0;i<3;i++)p->low[i]=where(p,q[0].data+4*i);
        for(int i=0;i<6;i++)p->mid[i]=where(p,q[1].data+4*i);
    }
    return 0;
}

/* Integral of 1/R over one straight edge. Near the edge avoid a
   subtraction of nearly equal distances in the denominator. */
static inline double line(double end_sum,double length,double u,double perpendicular2){
    if(length<.99999*end_sum)return log((end_sum+length)/(end_sum-length));
    double h=sqrt(max_d(perpendicular2,1.e-60));
    return asinh((u+length)/h)-asinh(u/h);
}

/* Integrate once in the difference triangle. On each of six
   sectors the autocorrelation of the indicator is A(1-r)^2. */
static double same(const Patch *p){
    double total=0.;
    for(int i=0;i<3;i++){
        double d=p->length[i],h=2.*p->area/d;
        vec r=sub(p->v[i],p->v[(i+2)%3]);
        double ends=p->length[(i+1)%3]+p->length[(i+2)%3];
        total+=line(ends,d,dot(r,p->edge[i]),h*h)/d;
    }
    return (4./3.)*total;
}

/* Average Newton potential of a uniformly charged triangle. */
static double potential(const Patch *p,vec x){
    vec u[3];
    double a[3];
    for(int i=0;i<3;i++){
        u[i]=sub(p->v[i],x);
        a[i]=len(u[i]);
    }
    double h=fabs(dot(u[0],p->normal));
    double s=0.;
    for(int i=0;i<3;i++){
        double d=dot(u[i],p->out[i]);
        s+=d*line(a[i]+a[(i+1)%3],p->length[i],dot(u[i],p->edge[i]),d*d+h*h);
    }
    if(h>0.){
        double den=a[0]*a[1]*a[2]+dot(u[0],u[1])*a[2]
                  +dot(u[0],u[2])*a[1]+dot(u[1],u[2])*a[0];
        s-=2.*h*atan2(2.*p->area*h,den);
    }
    return s/p->area;
}

static inline double outer_average(const Patch *a,const Patch *b,Quadrature rule){
    double s=0.;
    const double *w=rule.data;
    for(int i=0;i<rule.n;i++,w+=4)s+=w[3]*potential(b,where(a,w));
    return s;
}

static double value(const Patch *a,const Patch *b,const Quadrature *q,int level){
    double dist2=sq(sub(a->center,b->center));
    double cut=a->radius+b->radius;
    double radius2=cut*cut;
    double far=level==0?3.:level==1?6.:level==2?12.:24.;
    double mid=level==0?1.65:level==1?2.:level==2?3.:5.;
    if(dist2>=far*far*radius2){
        double v=0.;
        for(int i=0;i<3;i++)
            for(int j=0;j<3;j++)v+=1./len(sub(a->low[i],b->low[j]));
        return v/9.;
    }
    if(dist2>=mid*mid*radius2){
        double v=0.;
        for(int i=0;i<6;i++){
            double u=0.;
            for(int j=0;j<6;j++)u+=q[1].data[4*j+3]/len(sub(a->mid[i],b->mid[j]));
            v+=u*q[1].data[4*i+3];
        }
        return v;
    }
    double near=level==0?.95:level==1?1.12:level==2?1.4:2.;
    Quadrature test=q[dist2>=near*near*radius2?2:3];
    if(a->radius<.98*b->radius)return outer_average(a,b,test);
    if(b->radius<.98*a->radius)return outer_average(b,a,test);
    return .5*(outer_average(a,b,test)+outer_average(b,a,test));
}

/* The caller symmetrizes the sum. Assign each pair to the face with
   larger index, scatter into a private total and double off-diagonals. */
API int mean_charge(int offset,int step,int n,const Patch *p,const Quadrature *q,
                    int level,const volatile int *stop,double *out){
    for(int i=offset;i<n;i+=step){
        if(*stop)return 1;
        const Patch *a=p+i;
        vec v=mul(a->charge,same(a));
        for(int j=0;j<i;j++){
            if(!(j&255) && *stop)return 1;
            const Patch *b=p+j;
            double z=2.*value(a,b,q,level);
            v=add(v,mul(b->charge,z));
        }
        for(int j=0;j<3;j++)for(int l=0;l<3;l++)
            out[9*i+3*j+l]=component(a->charge,j)*component(v,l);
    }
    return 0;
}
