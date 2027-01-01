/* Signed intersections of a closed polyhedron with a Cartesian grid.
   Coordinates are in cell widths, relative to the lower grid corner.
   A column's integrated upward flux is the integral of min(1,max(0,z-k))
   over the oriented xy shadow of each face. Only the z bands cut by a
   face require separate integration. A reverse sum supplies the rest. */
#include "vector.h"

enum { LIMIT = 16 };
typedef struct { vec p[LIMIT]; int n; } Polygon;

static inline int append(Polygon *out,vec v){
    if(out->n==LIMIT)return -1;
    out->p[out->n++]=v;
    return 0;
}

/* Clip a convex polygon against a coordinate plane. Use the same
   endpoint ordering when an adjacent triangle traverses an edge in
   reverse. Clamped coordinates prevent drift on repeated cuts. */
static int clip(const Polygon *a,Polygon *b,int axis,double plane,int keep_high){
    b->n=0;
    if(a->n<3)return 0;
    vec u=a->p[a->n-1];
    double x=component(u,axis)-plane;
    for(int i=0;i<a->n;++i){
        vec v=a->p[i];
        double y=component(v,axis)-plane;
        if((x<0.&&y>0.)||(x>0.&&y<0.)){
            vec lo=x<0.?u:v,hi=x<0.?v:u;
            double alpha=(-min_d(x,y))/fabs(x-y);
            vec cut=add(lo,mul(sub(hi,lo),alpha));
            if(axis==0)cut.x=plane;
            else if(axis==1)cut.y=plane;
            else cut.z=plane;
            if(append(b,cut))return -1;
        }
        if((keep_high?y>=0.:y<=0.)&&append(b,v))return -1;
        u=v; x=y;
    }
    return 0;
}

static int band(const Polygon *a,Polygon *b,int axis,int cell){
    Polygon scratch;
    if(clip(a,&scratch,axis,cell,1))return -1;
    return clip(&scratch,b,axis,cell+1.,0);
}

static void bounds(const Polygon *a,int axis,double *lo,double *hi){
    *lo=*hi=component(a->p[0],axis);
    for(int i=1;i<a->n;++i){
        double x=component(a->p[i],axis);
        *lo=min_d(*lo,x);
        *hi=max_d(*hi,x);
    }
}

static inline double area(vec a,vec b,vec c){
    return .5*((b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x));
}

static inline int index_d(double x,int n){
    return (int)min_d(n,max_d(0.,x));
}

static double shadow(const Polygon *a){
    double sum=0.;
    for(int i=2;i<a->n;++i)sum+=area(a->p[0],a->p[i-1],a->p[i]);
    return sum;
}

static int column(const Polygon *xy,int nz,double *levels){
    double low,high;
    bounds(xy,2,&low,&high);
    if(high<=0.)return 0;
    if(low>=nz){
        levels[nz]+=shadow(xy);
        return 0;
    }
    if(high>nz){
        Polygon top;
        if(clip(xy,&top,2,nz,1))return -1;
        levels[nz]+=shadow(&top);
    }
    int start=index_d(low,nz),end=index_d(high,nz-1);
    for(int k=start;k<=end;++k){
        Polygon p;
        if(band(xy,&p,2,k))return -1;
        /* For linear height the centroid rule is exact. Constant
           integer-height faces enter only the interval starting at k. */
        double bottom=0.,top=0.;
        for(int j=2;j<p.n;++j){
            vec a=p.p[0],b=p.p[j-1],c=p.p[j];
            double w=area(a,b,c);
            double f=((a.z-k)+(b.z-k)+(c.z-k))/3.;
            bottom+=w*(1.-f);
            top+=w*f;
        }
        levels[k]+=bottom;
        levels[k+1]+=top;
    }
    return 0;
}

API int fw_cells(int n,const vec *triangles,int nx,int ny,int nz,double *flux){
    if(n<0||nx<=0||ny<=0||nz<=0||!triangles||!flux)return -1;
    for(int j=0;j<n;++j){
        const vec *t=triangles+3*(size_t)j;
        if(area(t[0],t[1],t[2])==0.)continue;
        Polygon triangle={{t[0],t[1],t[2]},3};
        double lo,hi;
        bounds(&triangle,0,&lo,&hi);
        int x0=index_d(lo,nx),x1=index_d(ceil(hi),nx);
        for(int x=x0;x<x1;++x){
            Polygon strip;
            if(band(&triangle,&strip,0,x))return -1;
            if(strip.n<3)continue;
            bounds(&strip,1,&lo,&hi);
            int y0=index_d(lo,ny),y1=index_d(ceil(hi),ny);
            for(int y=y0;y<y1;++y){
                Polygon xy;
                if(band(&strip,&xy,1,y))return -1;
                if(xy.n<3)continue;
                double *dst=flux+((size_t)x*ny+y)*((size_t)nz+1);
                if(column(&xy,nz,dst))return -1;
            }
        }
    }
    return 0;
}
