"""my helpers on top of lib"""
import sys
sys.path.insert(0,__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),*'../../../../../cross_review/results/fourth_round/scripts/po'.split('/')))
from lib import *
def split4(t):
    a,b,c=t[:,0],t[:,1],t[:,2]; ab,bc,ca=(a+b)/2,(b+c)/2,(c+a)/2
    return np.concatenate([np.stack(x,1) for x in ((a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca))])
def lev(t,L,g,r=True,**k): return db(field(t,L,g,r,**k)[...,:2])
def row(v): return ' '.join(f'{x:6.1f}' for x in v)
def drow(v): return ' '.join(f'{x:+6.1f}' for x in v)
def told3(name,ex,o,n,asp,groups=((0,10),(10,30),(30,60),(60,90),(90,150),(150,180)),below=20):
    """old and new less exact, within `below` dB of the peak"""
    for k,pol in ((1,'HH'),(0,'VV')):
        s=[]
        for a,b in groups:
            w=(asp>=a)&(asp<=b)
            if not w.any(): continue
            e=ex[w,k]; s.append(f'{a}-{b}: ex {10*np.log10(np.mean(10**(e/10))):6.1f} old {np.mean(o[w,k]-e):+5.1f} max{np.abs(o[w,k]-e).max():5.1f} new {np.mean(n[w,k]-e):+5.1f} max{np.abs(n[w,k]-e).max():5.1f}')
        some=ex[:,k]>ex[:,k].max()-below
        do,dn=np.abs(o[:,k]-ex[:,k]),np.abs(n[:,k]-ex[:,k])
        print(f'{name} {pol} right->wrong {int((some&(do<=3)&(dn>3)).sum())} wrong->right {int((some&(do>3)&(dn<=3)).sum())} of {int(some.sum())} (20 dB) || '+' | '.join(s),flush=True)
def edges(t,g,**k):
    b=MeshBody(MeshShape(t,**k),bounces=1); return b,b.edges_at(np.atleast_1d(g))
