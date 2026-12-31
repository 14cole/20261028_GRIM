/* Closest point on a triangle soup or its constrained lines. Double precision
   AABB tree. Original vertex order is preserved, including on distance ties. */
#include "vector.h"
#include <stdlib.h>
#include <float.h>

typedef struct {
    vec lo,hi;
    int start, count, left, right;
} Node;

typedef struct {
    const vec *t;
    int *order;
    Node *node;
    int next;
} Tree;

static vec minv(vec a,vec b){
    return (vec){min_d(a.x,b.x),min_d(a.y,b.y),min_d(a.z,b.z)};
}
static vec maxv(vec a,vec b){
    return (vec){max_d(a.x,b.x),max_d(a.y,b.y),max_d(a.z,b.z)};
}

static int build(Tree *tree, int first, int end, int depth){
    int root=tree->next++;
    Node *node=&tree->node[root];
    node->lo=(vec){DBL_MAX,DBL_MAX,DBL_MAX};
    node->hi=mul(node->lo,-1);
    for(int i=first;i<end;++i){
        const vec *p=tree->t+3*tree->order[i];
        for(int j=0;j<3;++j){
            node->lo=minv(node->lo,p[j]);
            node->hi=maxv(node->hi,p[j]);
        }
    }
    node->start=first;
    node->count=end-first;
    if(end-first<=8 || depth>=48)return root;
    vec d=sub(node->hi,node->lo);
    int axis=d.x>d.y?(d.x>d.z?0:2):(d.y>d.z?1:2);
    double split=1.5*component(add(node->lo,node->hi),axis);
    int m=first;
    for(int i=first;i<end;i++){
        int tid=tree->order[i];
        const vec *p=tree->t+3*tid;
        if(component(add(p[0],add(p[1],p[2])),axis)<split){
            tree->order[i]=tree->order[m];
            tree->order[m++]=tid;
        }
    }
    if(m==first || m==end)m=first+(end-first)/2;
    node->count=0;
    node->left=build(tree,first,m,depth+1);
    node->right=build(tree,m,end,depth+1);
    return root;
}

static double bound(const Node *node,vec x){
    return sq(sub(x,minv(node->hi,maxv(node->lo,x))));
}

static vec segment(vec p,vec a,vec b){
    vec v=sub(b,a);
    double g=sq(v);
    if(g==0)return a;
    return add(a,mul(v,max_d(0.,min_d(1.,dot(v,sub(p,a))/g))));
}

static vec closest(const vec *tri,vec p){
    vec a=tri[0],b=tri[1],c=tri[2];
    vec x=sub(b,a),y=sub(c,a),n=cross(x,y);
    double nn=sq(n);
    if(nn>0){
        vec r=sub(p,a);
        double u=dot(n,cross(r,y)),v=dot(n,cross(x,r));
        if(u>=0 && v>=0 && u+v<=nn)return sub(p,mul(n,dot(n,r)/nn));
    }
    vec f=segment(p,a,b),g=segment(p,b,c),h=segment(p,c,a);
    if(sq(sub(g,p))<sq(sub(f,p)))f=g;
    if(sq(sub(h,p))<sq(sub(f,p)))f=h;
    return f;
}

typedef struct {vec q; double d; int index;} Hit;
static void visit(const Tree *tree,int i,vec x,vec normal,Hit *hit){
    const Node *node=&tree->node[i];
    if(node->count){
        for(int k=node->start;k<node->start+node->count;++k){
            int j=tree->order[k];
            const vec *t=tree->t+3*j;
            if(sq(normal)>0 && dot(normal,cross(sub(t[1],t[0]),sub(t[2],t[0])))<=0)continue;
            vec q=closest(t,x);
            double d=sq(sub(q,x));
            if(d<hit->d || (d==hit->d && j<hit->index))*hit=(Hit){q,d,j};
        }
    }else{
        int a=node->left,b=node->right;
        double da=bound(&tree->node[a],x),db=bound(&tree->node[b],x);
        if(da<db){
            if(da<=hit->d)visit(tree,a,x,normal,hit);
            if(db<=hit->d)visit(tree,b,x,normal,hit);
        }else{
            if(db<=hit->d)visit(tree,b,x,normal,hit);
            if(da<=hit->d)visit(tree,a,x,normal,hit);
        }
    }
}

API int fw_project(int n,const vec *t,int count,const vec *x,const vec *normal,vec *q,int *indices){
    if(n<1 || n>100000000 || count<0)return -1;
    Tree tree={t,malloc(n*sizeof(int)),malloc(2*(size_t)n*sizeof(Node)),0};
    if(!tree.order || !tree.node){free(tree.order);free(tree.node);return -1;}
    for(int i=0;i<n;++i)tree.order[i]=i;
    build(&tree,0,n,0);
    for(int i=0;i<count;++i){
        Hit hit={{0,0,0},DBL_MAX,-1};
        visit(&tree,0,x[i],normal?normal[i]:(vec){0,0,0},&hit);
        q[i]=hit.q;
        indices[i]=hit.index;
    }
    free(tree.order);free(tree.node);
    return 0;
}

/* A normal projection onto the facing side of an air gap. The ordinary
   closest-point query returns the vertex itself. Bound the search by
   the requested mesh spacing and reject the back side of a thin solid. */
static void facing(const Tree *tree,int i,vec x,vec axis,Hit *hit){
    const Node *node=&tree->node[i];
    if(node->count){
        for(int k=node->start;k<node->start+node->count;++k){
            int j=tree->order[k];
            const vec *t=tree->t+3*j;
            vec normal=cross(sub(t[1],t[0]),sub(t[2],t[0]));
            double angle=dot(axis,normal),area2=sq(normal);
            if(angle>=0. || angle*angle<.25*area2)continue;
            vec q=closest(t,x),line=sub(q,x);
            double d=sq(line);
            if(!(d>0.) || d>hit->d)continue;
            double a=dot(axis,line),b=dot(normal,line);
            if(a<=0. || a*a<.25*d || b>=0. || b*b<.25*d*area2)continue;
            if(d<hit->d || j<hit->index)*hit=(Hit){q,d,j};
        }
        return;
    }
    int a=node->left,b=node->right;
    double da=bound(&tree->node[a],x),db=bound(&tree->node[b],x);
    if(da<db){
        if(da<=hit->d)facing(tree,a,x,axis,hit);
        if(db<=hit->d)facing(tree,b,x,axis,hit);
    }else{
        if(db<=hit->d)facing(tree,b,x,axis,hit);
        if(da<=hit->d)facing(tree,a,x,axis,hit);
    }
}

API int fw_clearance(int n,const vec *t,int count,const vec *x,const vec *normal,
                     double limit,vec *q,int *indices,const volatile int *stop){
    if(n<1 || n>100000000 || count<0 || !(limit>0.))return -1;
    Tree tree={t,malloc(n*sizeof(int)),malloc(2*(size_t)n*sizeof(Node)),0};
    if(!tree.order || !tree.node){free(tree.order);free(tree.node);return -1;}
    for(int i=0;i<n;++i)tree.order[i]=i;
    build(&tree,0,n,0);
    int status=0;
    for(int i=0;i<count;++i){
        if((i&255)==0 && *stop){status=1;break;}
        Hit hit={{0,0,0},limit*limit,-1};
        facing(&tree,0,x[i],normal[i],&hit);
        q[i]=hit.q;
        indices[i]=hit.index;
    }
    free(tree.order);free(tree.node);
    return status;
}

/* Greedy packing of independent closed vertex stars, short edges first. */
API int fw_independent(int n, int count, const int *pairs,
                       const int *offset, const int *neighbor, int *out){
    unsigned char *used=calloc((size_t)n,1);
    if(!used)return -1;
    int k=0;
    for(int i=0;i<count;i++){
        int a=pairs[2*i],b=pairs[2*i+1];
        if(used[a]||used[b])continue;
        out[k++]=i;
        used[a]=used[b]=1;
        for(int j=offset[a];j<offset[a+1];j++)used[neighbor[j]]=1;
        for(int j=offset[b];j<offset[b+1];j++)used[neighbor[j]]=1;
    }
    free(used);
    return k;
}
