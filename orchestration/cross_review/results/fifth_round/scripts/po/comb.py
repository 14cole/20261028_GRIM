"""comb.py TREE TEETH PIECES_ALONG PIECES_ACROSS GMIN GMAX NF: a plate with many low ribs, finely meshed: time and memory to find the edges"""
import resource
from shapes17 import *
teeth,na,nc=(int(v) for v in sys.argv[2:5]); G=np.geomspace(float(sys.argv[5]),float(sys.argv[6]),int(sys.argv[7]))
h,w,span=.1,.25,20.
P=[(0,-.5),(0,0)]
for i in range(teeth): x=.25+2*w*i; P+=[(x,0),(x,h),(x+w,h),(x+w,0)]
P+=[(P[-1][0]+.25,0),(P[-1][0]+.25,-.5)]
P=np.array(P,float)
def cut(P,m):
    out=[]
    for a,b in zip(P,np.roll(P,-1,axis=0)):
        k=max(1,round(np.linalg.norm(b-a)/(w/m))) if np.linalg.norm(b-a)<1 else 1; out+=[a+(b-a)*i/k for i in range(k)]
    return np.array(out)
Q=cut(P,nc); y=np.linspace(-span/2,span/2,na+1); X=np.stack([np.stack([Q[:,0],np.full(len(Q),v),Q[:,1]],1) for v in y]); n=len(Q); j=np.arange(n); k=(j+1)%n; out=[]
for i in range(na): a,b=X[i],X[i+1]; out+=[np.stack([a[j],a[k],b[k]],1),np.stack([a[j],b[k],b[j]],1)]
t=np.concatenate(out)*INCH
mem=lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6
t0=time.time(); s=MeshShape(t); t1=time.time(); m1=mem(); b=MeshBody(s,bounces=1); t2=time.time()
last=[time.time(),0.]
def check():
    now=time.time(); last[1]=max(last[1],now-last[0]); last[0]=now; return False
e=b.edges_at(G,check); t3=time.time()
print(f'{len(t)} triangles, {int(s.roundings.drawn.sum())} drawn edges, {len(G)} frequencies {G[0]:g}-{G[-1]:g} GHz: shape {t1-t0:.1f} s ({m1:.1f} GB), body {t2-t1:.1f} s, edges {t3-t2:.1f} s, {len(e.length)} edges, low steps {e.low.height.round(5)}, peak {mem():.1f} GB, longest wait for cancel {last[1]:.1f} s',flush=True)
