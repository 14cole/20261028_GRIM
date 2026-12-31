/* Optional convergence testing of singular and close ordered pairs.
   Observation coordinates are relative to the original test centroid.
   The source is always integrated analytically. */
typedef struct {vec v[3];double w;} Patch;

static void add_part(Patch *parts,int *count,vec x,vec y,vec z,double area){
    double fraction=.5*len(cross(sub(y,x),sub(z,x)))/area;
    if(fraction>1.e-15)parts[(*count)++]=(Patch){{x,y,z},fraction};
}

static int patches(Patch *parts,const Panel *a,const Panel *b,vec diff,int self){
    vec tri[3],center[3];
    for(int i=0;i<3;i++)tri[i]=mul(a->r[i],-1.);
    parts[0]=(Patch){{tri[0],tri[1],tri[2]},1.};
    /* The normal derivative has a steep transition along the projection
       of the other face as a gap tends to zero. Put that transition on
       patch edges even for unrelated diagonals on the two surfaces. */
    double h=max_d(a->h,b->h);
    if(self || fabs(dot(a->n,b->n))<.70 || fabs(dot(diff,b->n))>.55*h)return 1;
    int split=0;
    for(int j=0;j<3;j++){
        center[j]=add(diff,b->r[j]);
        double lo=h*10.;
        for(int i=0;i<3;i++){
            double d=dot(add(center[j],tri[i]),b->out[j]);
            lo=min_d(lo,d);
            if(d>1.e-13*h)split=1;
        }
        if(lo>=-1.e-13*h)return 1;
    }
    if(!split)return 1;
    /* Use the whole arrangement of three lines. A fan about the vertex
       mean of each nontriangle is invariant to the two vertex orderings.
       Each clip can add at most one vertex to a convex polygon. */
    int count=0;
    for(int mask=0;mask<8;mask++){
        vec p[10],next[10];
        int n=3;
        memcpy(p,tri,sizeof(tri));
        for(int j=0;j<3 && n>=3;j++){
            double d[10];
            for(int i=0;i<n;i++){
                d[i]=dot(add(center[j],p[i]),b->out[j]);
                if(mask&(1<<j))d[i]=-d[i];
                if(fabs(d[i])<1.e-13*h)d[i]=0.;
            }
            int m=0;
            for(int i=0;i<n;i++){
                int k=(i+1)%n;
                if(d[i]<=0.)next[m++]=p[i];
                if(d[i]*d[k]<0.)
                    next[m++]=add(p[i],mul(sub(p[k],p[i]),d[i]/(d[i]-d[k])));
            }
            n=m;
            memcpy(p,next,(size_t)n*sizeof(vec));
        }
        if(n==3)add_part(parts,&count,p[0],p[1],p[2],a->area);
        if(n>3){
            vec c={0};
            for(int j=0;j<n;j++)c=add(c,p[j]);
            c=mul(c,1./n);
            for(int j=0;j<n;j++)add_part(parts,&count,c,p[j],p[(j+1)%n],a->area);
        }
    }
    return count?count:1;
}

static Moments patch_moments(const Panel *a,const Panel *b,const Params *op,
                            vec diff,const Patch *parts,int count,Rule rule,int gradient){
    Moments m={0};
    for(int j=0;j<count;j++){
        const vec *v=parts[j].v;
        for(int l=0;l<rule.n;l++){
            const double *w=rule.data+4*l;
            vec u=add(add(mul(v[0],w[0]),mul(v[1],w[1])),mul(v[2],w[2]));
            vec delta=add(diff,u);
            Potential f=near_field(b,delta,op,gradient);
            double q=parts[j].w*w[3];
            z s=f.s*q;
            m.s+=s;
            m.u=plus(m.u,cmul(u,s));
            m.v=plus(m.v,scale(f.v,q));
            m.w+=q*inner(u,f.v);
            if(gradient){
                vec test=op->both?u:cross(u,a->n);
                cv g=scale(f.g,q);
                cv r=outer(mul(delta,-1.),g);
                m.g=plus(m.g,g);
                m.h=plus(m.h,r);
                m.j=plus(m.j,outer(test,g));
                m.curl+=inner(test,r);
            }
        }
    }
    return m;
}

static inline double energy(z x){
    return creal(x)*creal(x)+cimag(x)*cimag(x);
}

static double discrepancy(const Panel *a,const Panel *b,const Params *op,
                          const Moments *left,const Moments *right,int gradient){
    double num=0.,den=0.,ng=0.,dg=0.;
    for(int i=0;i<3;i++){
        vec test=op->both?a->r[i]:cross(a->r[i],a->n);
        for(int j=0;j<3;j++){
            z v=potential_entry(a,b,right,i,j);
            num+=energy(v-potential_entry(a,b,left,i,j));
            den+=energy(v);
            if(gradient){
                z g=curl_entry(test,b->r[j],right);
                ng+=energy(g-curl_entry(test,b->r[j],left));
                dg+=energy(g);
            }
        }
    }
    double err=energy(left->s-right->s)/(energy(right->s)+1.e-90);
    err=max_d(err,num/(den+1.e-90));
    /* A small absolute floor for essentially coplanar curl matrices. */
    return sqrt(max_d(err,ng/(dg+1.e-18)));
}

static Moments controlled(const Panel *a,const Panel *b,const Params *op,int self,
                          const Rule *rules,double *info,int row,int col,const volatile int *stop){
    Patch parts[80];
    vec diff=sub(a->c,b->c);
    int count=patches(parts,a,b,diff,self);
    int gradient=!self && (op->both || op->share>0.);
    if(gradient && sq(cross(a->n,b->n))<1.e-26 &&
            fabs(dot(diff,b->n))<1.e-14*max_d(a->h,b->h))gradient=0;
    Moments result={0};
    double err=0.;
    info[1]+=1.;
    if(count>1)info[7]+=1.;
    for(int k=0;k<6;k++){
        if(*stop)return result;
        Moments m=patch_moments(a,b,op,diff,parts,count,rules[k],gradient);
        info[6]=max_d(info[6],(double)rules[k].n);
        info[8]+=(double)(rules[k].n*count);
        if(k)err=discrepancy(a,b,op,&result,&m,gradient);
        result=m;
        if(k && err<=info[0])break;
    }
    if(err>info[0])info[2]+=1.;
    if(err>info[3]){info[3]=err;info[4]=row;info[5]=col;}
    return result;
}

static int partition_near(Moments *m,const Panel *a,const Panel *b,const Params *op,
                          vec diff,int gradient){
    if(fabs(dot(a->n,b->n))<.85 || fabs(dot(diff,b->n))>.2*max_d(a->h,b->h))return 0;
    Patch parts[80];
    int count=patches(parts,a,b,diff,0);
    if(count<=1)return 0;
    *m=patch_moments(a,b,op,diff,parts,count,op->both?op->near:op->self,gradient);
    return 1;
}
