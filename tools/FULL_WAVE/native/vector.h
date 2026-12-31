#ifndef FW_VECTOR_H
#define FW_VECTOR_H
#include <stdint.h>
#include <math.h>
#include <stddef.h>

#if defined(_WIN32)
#define API __declspec(dllexport)
#else
#define API __attribute__((visibility("default")))
#endif

typedef struct { double x,y,z; } vec;

static inline vec add(vec a,vec b){return (vec){a.x+b.x,a.y+b.y,a.z+b.z};}
static inline vec sub(vec a,vec b){return (vec){a.x-b.x,a.y-b.y,a.z-b.z};}
static inline vec mul(vec a,double w){return (vec){a.x*w,a.y*w,a.z*w};}
static inline double dot(vec a,vec b){return a.x*b.x+a.y*b.y+a.z*b.z;}
static inline vec cross(vec a,vec b){
    return (vec){a.y*b.z-a.z*b.y,a.z*b.x-a.x*b.z,a.x*b.y-a.y*b.x};
}
static inline double sq(vec a){return dot(a,a);}
static inline double len(vec a){return sqrt(sq(a));}
static inline vec normalized(vec a){return mul(a,1./len(a));}
static inline double component(vec a,int k){return k==0?a.x:k==1?a.y:a.z;}
static inline double min_d(double x,double y){return x<y?x:y;}
static inline double max_d(double x,double y){return x>y?x:y;}
#endif
