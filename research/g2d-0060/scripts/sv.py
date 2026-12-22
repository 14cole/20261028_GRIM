# singular values of every nested far list, in units of stock's own truncation limit, with list norms (development shapes only)
import sys,os,run,numpy as np,scipy.linalg as la,collections
from ghost_backend.compressed import nested as N
name,s,fs=sys.argv[1],float(sys.argv[2]),float(sys.argv[3])
rec=[];o=la.svd
def svd(a,**k):
    r=o(a,**k);rec.append((r[1],sys._getframe(1).f_locals.get('t'),sys._getframe(1).f_locals.get('m'),sys._getframe(1).f_locals.get('w'),sys._getframe(1).f_locals.get('targets'),sys._getframe(1).f_locals.get('scales'),sys._getframe(1).f_locals.get('svd_fraction')))
    if rec[-1][4] is not None:
        _,t,m,w,T,S,f=rec[-1];rec[-1]=(r[1],T[t].tolerance*S[t]*np.sqrt(m/w)*f,m,w,t,S[t])
    return r
N.la=type('L',(),{k:getattr(la,k) for k in dir(la) if k[0]!='_'});N.la.svd=staticmethod(svd)
F,m,w=run.call(name,s,'compressed',4,fs)
def rank(g):return np.mean([g(x[0],x[1]) for x in rec])
def cut(sg,lim):
    t=np.hypot.accumulate(sg[::-1])[::-1];return int((t>lim).sum())
print(name,'lists',len(rec),'wall %.0f'%w)
for q in(1,.5,.3,.2,.1,.05,.03,.01):print('trunc',q,'mean rank %.1f'%rank(lambda sg,l:cut(sg,q*l)),'weighted %.1f'%(sum(cut(x[0],q*x[1])*(x[2]+x[3]) for x in rec)/sum(x[2]+x[3] for x in rec)))
for q in(1e-12,5e-13,2e-13,1e-13,5e-14,2e-14):print('floor',q,'with trunc .1: weighted %.1f'%(sum(cut(x[0],max(.1*x[1],q*np.linalg.norm(x[0])))*(x[2]+x[3]) for x in rec)/sum(x[2]+x[3] for x in rec)))
big=sorted(rec,key=lambda x:-(x[2]+x[3])*cut(x[0],.1*x[1]))[:3]
for x in big:print('list',x[2],x[3],'norm/limit %.1e'%(np.linalg.norm(x[0])/x[1]),'sv/limit',['%.1e'%v for v in (x[0]/x[1])[::max(1,len(x[0])//16)]])
