/* Single signed destinations on selected half triangles, including
   empty rows. Leave unsupported maps in the ordinary kernel. */
static int fill_half(const Map *map,int *direct,int count,const int *face,int shift,int both) {
    for(int i=0;i<count;i++){
        for(int m=0;m<=both;m++){
            int first=3*face[i]+shift*m;
            for(int j=first;j<first+3;j++){
                int a=map->start[j],b=map->start[j+1];
                if(a==b){
                    direct[j]=0;
                }else{
                    if(b-a!=1 || fabs(map->value[a])!=1. || map->index[a]==INT32_MAX)return 0;
                    direct[j]=(map->index[a]+1)*(map->value[a]<0.?-1:1);
                }
            }
        }
    }
    return 1;
}

static inline void deposit(z *out,int test,int src,double re,double im) {
    if(!src)return;
    z *p=out+abs(src)-1;
    __m128d value=_mm_set_pd(im,re);
    uint64_t s=(uint64_t)((test^src)<0)<<63;
    __m128d v;
    memcpy(&v,p,sizeof(v));
    value=_mm_xor_pd(value,_mm_castsi128_pd(_mm_set1_epi64x((int64_t)s)));
    v=_mm_add_pd(v,value);
    memcpy(p,&v,sizeof(v));
}
