/* Only attempt common-interval evaluation on electrically short panels.
   A false prediction affects speed only. All distances are still checked. */
static int short_set(const double *p,int64_t count,int q,double k2) {
    for(int64_t i=0;i<count;i++) {
        const double *a=p+2*i*q;
        double dx=a[0]-a[2*q-2],dy=a[1]-a[2*q-1];
        if(!(k2*(dx*dx+dy*dy)<=.15*.15))return 0;
    }
    return 1;
}
