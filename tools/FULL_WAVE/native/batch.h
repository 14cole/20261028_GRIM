/* Included separately for 4 and 8 lanes. Each lane carries one triangle
   pair through the same three- or six-point far rule as moments.
   No vector ISA is needed to decide whether this routine can be called.
   Mixed near/far groups fall back as a unit, preserving scatter order. */
static int __attribute__((target(ISA),noinline))
BATCH(int i, const int *cols, const Panel *cache, const Params *op,
      const Map *r, const Map *c, int width, z *out, int shift){
    typedef double W __attribute__((vector_size(LANES*8)));
    typedef long long Mask __attribute__((vector_size(LANES*8)));
    const Panel *a=cache+i;
    W diff[3],h,y[3][3];
    for(int l=0;l<LANES;l++){
        const Panel *b=cache+cols[l];
        diff[0][l]=a->c.x-b->c.x;
        diff[1][l]=a->c.y-b->c.y;
        diff[2][l]=a->c.z-b->c.z;
        h[l]=max_d(a->h,b->h);
    }
    W d2=diff[0]*diff[0]+diff[1]*diff[1]+diff[2]*diff[2];
    Mask ok=(d2>=16.00000001*h*h) & (d2*op->ak*op->ak<1.e12);
    if(!__builtin_reduce_and(ok))return 0;
    for(int j=0;j<3;j++){
        for(int l=0;l<LANES;l++){
            vec e=cache[cols[l]].r[j];
            y[j][0][l]=e.x;
            y[j][1][l]=e.y;
            y[j][2][l]=e.z;
        }
    }
    int gradient=op->both || op->share>0.;
#ifdef SIX
    enum { samples=6 };
    /* Match point() for arbitrary nodes and weights. The six vector
       offsets are independent of the observation quadrature point. */
    W nodes[samples][3];
    for(int q=0;q<samples;q++){
        const double *w=op->far.data+4*q;
        for(int k=0;k<3;k++)
            nodes[q][k]=(w[2]-w[0])*y[0][k]+(w[2]-w[1])*y[1][k];
    }
#else
    enum { samples=3 };
#endif
    W S[2]={0},U[2][3]={0},V[2][3]={0},T[2]={0};
    W G[2][3]={0},H[2][3]={0},J[2][3]={0},curl[2]={0};
    for(int p=0;p<samples;p++){
#ifdef SIX
        const double *wp=op->far.data+4*p;
        vec u=point(a,wp);
#else
        vec u=mul(a->r[p],-.5);
#endif
        vec probe=op->both?u:cross(u,a->n);
        double source[]={u.x,u.y,u.z},test[]={probe.x,probe.y,probe.z};
        W delta[3]={diff[0]+u.x,diff[1]+u.y,diff[2]+u.z};
        W sw[2]={0},vw[2][3]={0},gw[2][3]={0};
        for(int q=0;q<samples;q++){
#ifdef SIX
            const W *v=nodes[q];
            double weight=wp[3]*op->far.data[4*q+3];
#else
            W v[3]={-.5*y[q][0],-.5*y[q][1],-.5*y[q][2]};
            double weight=1./9.;
#endif
            W d[3]={delta[0]-v[0],delta[1]-v[1],delta[2]-v[2]};
            W radius2=d[0]*d[0]+d[1]*d[1]+d[2]*d[2];
            W radius=VSQRT(radius2);
            W theta=creal(op->k)*radius;
            W n=(theta*(1./(2.*PI))+0x1.8p52)-0x1.8p52;
            W phase=(theta-n*(2.*PI))-n*2.4492935982947064e-16;
            Mask sign=(Mask)SET1(-0.);
            W x=(W)((Mask)phase & ~sign);
            W t=VMIN(x,PI-x);
            W b=t*t;
            /* Evaluate cos and sin on [0,pi/2]. Avoid changing the
               geometry arithmetic when using fused instructions. */
            W sn=b*(1./355687428096000.)-1./1307674368000.;
            W cs=b*(-1./6402373705728000.)+1./20922789888000.;
#define COEFF(a) SET1(a)
            sn=VFMA(b,sn,COEFF(1./6227020800.)); cs=VFMA(b,cs,COEFF(-1./87178291200.));
            sn=VFMA(b,sn,COEFF(-1./39916800.));   cs=VFMA(b,cs,COEFF(1./479001600.));
            sn=VFMA(b,sn,COEFF(1./362880.));     cs=VFMA(b,cs,COEFF(-1./3628800.));
            sn=VFMA(b,sn,COEFF(-1./5040.));      cs=VFMA(b,cs,COEFF(1./40320.));
            sn=VFMA(b,sn,COEFF(1./120.));        cs=VFMA(b,cs,COEFF(-1./720.));
            sn=VFMA(b,sn,COEFF(-1./6.));         cs=VFMA(b,cs,COEFF(1./24.));
            sn=VFMA(b*t,sn,t);                  cs=VFMA(b,cs,COEFF(-.5));
            cs=VFMA(b,cs,COEFF(1.));
#undef COEFF
            W f=weight/radius;
#ifdef DAMPED
            /* Use the same cutoff and degree-13 polynomial as decay().
               packed is 1.5*2^52 plus an integral exponent in [-1021,0].
               The low 12 bits hold that signed exponent modulo 4096.
               Shift them to the exponent field and add the bias using
               unsigned wraparound, avoiding a vector double-to-int64 cast. */
            typedef unsigned long long Bits __attribute__((vector_size(LANES*8)));
            W loss=cimag(op->k)*radius;
            W safe=-VMIN(-loss,SET1(708.));
            W packed=safe*1.44269504088896340736+0x1.8p52;
            W power=packed-0x1.8p52;
            W mant=(safe-power*.69314718036912381649)-power*1.90821492927058781614e-10;
            W binary=(W)(((Bits)packed<<52)+(Bits)SET1(1.));
            W r2=mant*mant;
            W even=SET1(1./479001600.),odd=SET1(1./6227020800.);
            even=VFMA(r2,even,SET1(1./3628800.)); odd=VFMA(r2,odd,SET1(1./39916800.));
            even=VFMA(r2,even,SET1(1./40320.));   odd=VFMA(r2,odd,SET1(1./362880.));
            even=VFMA(r2,even,SET1(1./720.));     odd=VFMA(r2,odd,SET1(1./5040.));
            even=VFMA(r2,even,SET1(1./24.));      odd=VFMA(r2,odd,SET1(1./120.));
            even=VFMA(r2,even,SET1(.5));          odd=VFMA(r2,odd,SET1(1./6.));
            W expval=binary*(1.+VFMA(r2,VFMA(mant,odd,even),mant));
            f*=(W)((Mask)expval&(loss>=-708.));
#endif
            W wave[2]={f*(W)((Mask)cs^(sign&(x>PI*.5))),
                       -f*(W)((Mask)sn^(sign&(Mask)phase))};
            for(int w=0;w<2;w++){
                sw[w]+=wave[w];
                for(int k=0;k<3;k++)vw[w][k]=VFMA(v[k],wave[w],vw[w][k]);
            }
            if(gradient){
                W inv=-1./radius2;
#ifdef DAMPED
                W grad[2]={((1.-loss)*wave[0]-theta*wave[1])*inv,
                           ((1.-loss)*wave[1]+theta*wave[0])*inv};
#else
                W grad[2]={(wave[0]-theta*wave[1])*inv,(wave[1]+theta*wave[0])*inv};
#endif
                for(int w=0;w<2;w++)
                    for(int k=0;k<3;k++)gw[w][k]=VFMA(d[k],grad[w],gw[w][k]);
            }
        }
        for(int w=0;w<2;w++){
            S[w]+=sw[w];
            for(int k=0;k<3;k++){
                U[w][k]+=source[k]*sw[w];
                V[w][k]+=vw[w][k];
                T[w]+=source[k]*vw[w][k];
                if(gradient){
                    int l=(k+1)%3,m=(k+2)%3;
                    W v=delta[m]*gw[w][l]-delta[l]*gw[w][m];
                    G[w][k]+=gw[w][k];
                    H[w][k]+=v;
                    J[w][k]+=test[l]*gw[w][m]-test[m]*gw[w][l];
                    curl[w]+=test[k]*v;
                }
            }
        }
    }
#ifndef DAMPED
    const double e=op->k0*creal(op->mu)*(.25/FOURPI)*(1.-op->share);
    const double s=-(1.-op->share)/(op->k0*creal(op->eps)*FOURPI);
    const double m=op->k0*creal(op->eps)*(.25/FOURPI);
    const double d=-1./(op->k0*creal(op->mu)*FOURPI);
#else
#define REAL_SUM(a,b) ((creal(a)*v0[0]-cimag(a)*v0[1])+(creal(b)*S[0]-cimag(b)*S[1]))
#define IMAG_SUM(a,b) ((creal(a)*v0[1]+cimag(a)*v0[0])+(creal(b)*S[1]+cimag(b)*S[0]))
#endif
    const double rot=(op->both?1.:-op->share)*(.25/FOURPI);
    for(int p=0;p<3;p++){
        int row=3*i+p;
        int je=r->start[row]!=r->start[row+1];
        int jm=op->both && r->start[row+shift]!=r->start[row+shift+1];
        if(!je && !jm)continue;
        vec x=a->r[p],tx=op->both?x:cross(x,a->n);
        double v[]={x.x,x.y,x.z},t[]={tx.x,tx.y,tx.z};
        W constant[2],linear[2][3],c0[2]={0},c1[2][3]={0};
        for(int w=0;w<2;w++){
            constant[w]=T[w];
            if(gradient)c0[w]=curl[w];
            for(int k=0;k<3;k++){
                constant[w]+=v[k]*V[w][k];
                linear[w][k]=U[w][k]+v[k]*S[w];
                if(gradient){
                    int l=(k+1)%3,h=(k+2)%3;
                    c0[w]+=t[k]*H[w][k];
                    c1[w][k]=J[w][k]+(t[l]*G[w][h]-t[h]*G[w][l]);
                }
            }
        }
        for(int q=0;q<3;q++){
            W v0[2],c2[2]={0};
            for(int w=0;w<2;w++){
                v0[w]=constant[w];
                c2[w]=c0[w];
                for(int k=0;k<3;k++){
                    v0[w]=VFMA(y[q][k],linear[w][k],v0[w]);
                    if(gradient)c2[w]=VFMA(y[q][k],c1[w][k],c2[w]);
                }
                c2[w]*=rot;
            }
#ifdef DAMPED
            W re=REAL_SUM(op->electric,op->scalar),im=IMAG_SUM(op->electric,op->scalar);
#else
            W re=-e*v0[1]-s*S[1],im=e*v0[0]+s*S[0];
#endif
            if(!op->both){
                re+=c2[0]; im+=c2[1];
                for(int l=0;l<LANES;l++)scatter(out,width,r,row,c,3*cols[l]+q,re[l]+I*im[l]);
            }else{
#ifdef DAMPED
                W mr=REAL_SUM(op->magnetic,op->dual),mi=IMAG_SUM(op->magnetic,op->dual);
#undef REAL_SUM
#undef IMAG_SUM
#else
                W mr=m*v0[1]+d*S[1],mi=-m*v0[0]-d*S[0];
#endif
                for(int l=0;l<LANES;l++){
                    int j=3*cols[l]+q;
                    z k=c2[0][l]+I*c2[1][l];
                    if(je){
                        scatter(out,width,r,row,c,j,re[l]+I*im[l]);
                        scatter(out,width,r,row,c,j+shift,k);
                    }
                    if(jm){
                        scatter(out,width,r,row+shift,c,j,k);
                        scatter(out,width,r,row+shift,c,j+shift,mr[l]+I*mi[l]);
                    }
                }
            }
        }
    }
    return 1;
}
#undef BATCH
#undef LANES
#undef ISA
#undef VSQRT
#undef VMIN
#undef VFMA
#undef SET1
