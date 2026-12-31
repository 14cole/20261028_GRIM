/* Local scratch encoding for single-precision off-diagonal matrix pieces.
   Blocks hold one float maximum and 32 signed fixed-point components.
   All arithmetic using the decoded matrix remains single or double. */
#include "vector.h"
#include <string.h>

#define NCOMP 32
#define TOP 8388607

API double fw_pack24(int n,const float *src,unsigned char *dst){
    double err=0.,energy=0.;
    while(n>0){
        int count=n>NCOMP?NCOMP:n;
        float peak=0.;
        for(int j=0;j<count;j++){
            float x=fabsf(src[j]);
            if(!isfinite(x))return -1.;
            if(x>peak)peak=x;
        }
        memcpy(dst,&peak,sizeof(peak));
        dst+=sizeof(peak);
        double expand=(double)peak/TOP;
        double reduce=peak>0.f?(double)TOP/peak:0.;
        for(int j=0;j<count;j++){
            double x=src[j],s=x*reduce;
            int q=(int)(s+(s<0.?-.5:.5));
            uint32_t u=(uint32_t)q;
            dst[0]=(unsigned char)u;
            dst[1]=(unsigned char)(u>>8);
            dst[2]=(unsigned char)(u>>16);
            dst+=3;
            double delta=x-(float)(q*expand);
            err+=delta*delta;
            energy+=x*x;
        }
        if(count<NCOMP)memset(dst,0,3*(NCOMP-count));
        src+=count;
        n-=count;
    }
    return energy>0.?sqrt(err/energy):0.;
}

API int fw_unpack24(int n,const unsigned char *src,float *dst){
    while(n>0){
        int count=n>NCOMP?NCOMP:n;
        float peak;
        memcpy(&peak,src,sizeof(peak));
        if(!isfinite(peak) || peak<0.f)return -1;
        src+=sizeof(peak);
        double expand=(double)peak/TOP;
        for(int j=0;j<count;j++){
            uint32_t v=src[0]|((uint32_t)src[1]<<8)|((uint32_t)src[2]<<16);
            int q=(int)(v^0x800000u)-0x800000;
            if(q< -TOP)return -1;
            dst[j]=(float)(q*expand);
            src+=3;
        }
        dst+=count;
        n-=count;
    }
    return 0;
}
