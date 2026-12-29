"""big.py TREE CELLS STEPS GHZ...: time and memory to find the edges on a rounded block with many triangles, and cancelling"""
import resource, threading
from shapes17 import *
box=load(R/'UPD-212/rounded_block.py')['block']; cells,n=int(sys.argv[2]),int(sys.argv[3]); G=[float(a) for a in sys.argv[4:]]
t=box((40,30,10.),.125,n,cells); mem=lambda: resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1e6
t0=time.time(); s=MeshShape(t); t1=time.time(); m1=mem(); b=MeshBody(s,bounces=1); t2=time.time(); e=b.edges_at(G); t3=time.time()
print(f'{len(t)} triangles, {G} GHz: shape {t1-t0:.1f} s ({m1:.1f} GB), body {t2-t1:.1f} s, edges {t3-t2:.1f} s, {len(e.length)} edges, peak {mem():.1f} GB',flush=True)
# longest wait between cancel checks
last=[time.time(),0.]
def check():
    now=time.time(); last[1]=max(last[1],now-last[0]); last[0]=now; return False
last[0]=time.time(); b.edges_at(G,check); last[1]=max(last[1],time.time()-last[0]); print(f'longest wait between two looks at cancel: {last[1]:.1f} s')
