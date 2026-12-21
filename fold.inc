/* Eight columns of real-valued partial integrals, in observation order. */
WIDE_INLINE void fold8(const double a[6][2][8],int offset,int q,const double *wp,
                       int64_t plane,double *s,double *k){
    __m512d x[8],u[8],v[8],y[8];
    for(int z=0;z<8;z++){
        int c=offset+(k?2*(z/4):0)+(z&1);
        x[z]=_mm512_loadu_pd(a[c][(z>>1)&1]);
    }
    for(int i=0;i<8;i+=2){
        u[i]=_mm512_unpacklo_pd(x[i],x[i+1]);u[i+1]=_mm512_unpackhi_pd(x[i],x[i+1]);
    }
    for(int i=0;i<8;i+=4)for(int j=i;j<i+2;j++){
        v[j]=_mm512_shuffle_f64x2(u[j],u[j+2],0x44);
        v[j+2]=_mm512_shuffle_f64x2(u[j],u[j+2],0xee);
    }
    for(int i=0;i<4;i++){
        int j=4*(i/2)+(i&1);
        y[j]=_mm512_shuffle_f64x2(v[i],v[i+4],0x88);
        y[j+2]=_mm512_shuffle_f64x2(v[i],v[i+4],0xdd);
    }
    #define TWO(d,n,m) _mm256_loadu2_m128d((d)+2*(m)*plane,(d)+2*(n)*plane)
    __m256d a0=k?TWO(s,0,1):TWO(s,0,2),a1=k?TWO(s,2,3):TWO(s,1,3);
    __m512d l=_mm512_insertf64x4(_mm512_castpd256_pd512(a0),k?TWO(k,0,1):a0,1);
    __m512d r=_mm512_insertf64x4(_mm512_castpd256_pd512(a1),k?TWO(k,2,3):a1,1);
    #undef TWO
    for(int i=0;i<q;i++){
        l=_mm512_add_pd(l,_mm512_mul_pd(y[i],_mm512_set1_pd(wp[2*i])));
        r=_mm512_add_pd(r,_mm512_mul_pd(y[i],_mm512_set1_pd(wp[2*i+1])));
    }
    #define PUT(x,m,d,n) _mm_storeu_pd((d)+2*(n)*plane,_mm512_extractf64x2_pd(x,m))
    PUT(l,0,s,0);PUT(l,1,s,k?1:2);PUT(r,0,s,k?2:1);PUT(r,1,s,3);
    if(k){PUT(l,2,k,0);PUT(l,3,k,1);PUT(r,2,k,2);PUT(r,3,k,3);}
    #undef PUT
}
