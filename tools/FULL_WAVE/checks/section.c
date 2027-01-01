/* Experimental section moments in cut material cells. Compile this
   file alone to reuse the polygon routines of the installed kernel. */
#include "../native/cells.c"

/* Accumulate the first two moments of the distribution of unit normals.
   Areas are in cell-width units. Routes below zero omit inactive cells.
   Clipping *must* include vertical faces with zero upward flux. */
static void section(const Polygon *p,vec normal,double *q){
    vec sum={0};
    for(int j=2;j<p->n;j++){
        vec u=sub(p->p[j-1],p->p[0]),v=sub(p->p[j],p->p[0]);
        sum=add(sum,cross(u,v));
    }
    double weight=.5*len(sum);
    vec a=mul(normal,weight);
    q[0]+=a.x; q[1]+=a.y; q[2]+=a.z;
    q[3]+=a.x*normal.x; q[4]+=a.y*normal.y; q[5]+=a.z*normal.z;
    q[6]+=a.y*normal.z; q[7]+=a.z*normal.x; q[8]+=a.x*normal.y;
}

API int fw_section(int n,const vec *t,int nx,int ny,int nz,
                   const int *route,int count,double *out){
    if(n<0||nx<=0||ny<=0||nz<=0||count<=0||!t||!route||!out)return -1;
    const double tol=1.5e-14*max_d(nx,max_d(ny,nz));
    for(int i=0;i<n;i++,t+=3){
        vec normal=cross(sub(t[1],t[0]),sub(t[2],t[0]));
        double length=len(normal);
        if(length==0.)continue;
        normal=mul(normal,1./length);
        Polygon triangle={{t[0],t[1],t[2]},3};
        /* A face on the grid plane is outside both open cells.
           Snap only within coordinate roundoff, before clipping. */
        for(int j=0;j<3;j++){
            vec *p=triangle.p+j;
            if(fabs(p->x-round(p->x))<=tol)p->x=round(p->x);
            if(fabs(p->y-round(p->y))<=tol)p->y=round(p->y);
            if(fabs(p->z-round(p->z))<=tol)p->z=round(p->z);
        }
        double lo,hi;
        bounds(&triangle,0,&lo,&hi);
        int x0=index_d(lo,nx),x1=index_d(ceil(hi),nx);
        for(int x=x0;x<x1;x++){
            Polygon strip;
            if(band(&triangle,&strip,0,x))return -1;
            if(strip.n<3)continue;
            bounds(&strip,1,&lo,&hi);
            int y0=index_d(lo,ny),y1=index_d(ceil(hi),ny);
            for(int y=y0;y<y1;y++){
                Polygon xy;
                if(band(&strip,&xy,1,y))return -1;
                if(xy.n<3)continue;
                bounds(&xy,2,&lo,&hi);
                int z0=index_d(lo,nz),z1=index_d(ceil(hi),nz);
                const int *ids=route+((size_t)x*ny+y)*nz;
                for(int z=z0;z<z1;z++){
                    int target=ids[z];
                    if(target<0)continue;
                    if(target>=count)return -1;
                    Polygon p;
                    if(band(&xy,&p,2,z))return -1;
                    if(p.n>=3)section(&p,normal,out+9*(size_t)target);
                }
            }
        }
    }
    return 0;
}
