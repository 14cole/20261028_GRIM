"""Self-checks of the series, none of which use GHOST: known special cases, invariance, reciprocity, energy and order convergence."""
import numpy as np
from scipy import special
from series import *
out={}
ang=np.array([0.,17.,61.3,144.,233.7,301.])
trio=[dict(c=(-.21,.03),a=.13,kind='pec'),dict(c=(.06,.17),a=.11,eps=4-.3j,mu=1.8-.2j),dict(c=(.05,-.14),a=.17,eps=9-.02j,inside=[dict(c=(.09,-.12),a=.06,eps=2.),dict(c=(-.03,-.18),a=.04,kind='pec')])]
clear=[dict(c=(-.21,.03),a=.13,kind='pec'),dict(c=(.06,.17),a=.11,eps=4.,mu=1.8),dict(c=(.05,-.14),a=.17,eps=9.,inside=[dict(c=(.09,-.12),a=.06,eps=2.),dict(c=(-.03,-.18),a=.04,kind='pec')])]
for pol in('VV','HH'):
    F=lambda b,x=26,**kw:fields(b,1.,ang,pol,x,**kw)
    f=F(trio);r=lambda x,y:float(abs(x-y).max()/abs(y).max())
    out[pol,'order 26 to 34']=r(F(trio,34),f)
    # moving everything by t multiplies backscatter by exp(2jk d.t); rotating shifts the angle
    t=np.array([.37,-.81]);k=2*np.pi*1e9/C0
    def mv(b,g):return [{**x,'c':tuple(g(np.array(x['c']))),**({'inside':mv(x['inside'],g)} if x.get('inside') else {})} for x in b]
    d=np.array([np.cos(np.radians(ang)),np.sin(np.radians(ang))]);out[pol,'translation']=r(F(mv(trio,lambda c:c+t)),f*np.exp(2j*k*(t@d)))
    al=.7;rot=np.array([[np.cos(al),-np.sin(al)],[np.sin(al),np.cos(al)]])
    out[pol,'rotation']=r(fields(mv(trio,lambda c:rot@c),1.,ang+np.degrees(al),pol),f)
    out[pol,'reciprocity']=r(fields(trio,1.,ang,pol,observe=ang[::-1]+11),fields(trio,1.,ang[::-1]+11,pol,observe=ang))
    out[pol,'energy lossless - 1']=extinction_balance(clear,1.,33.,pol)-1
    out[pol,'energy lossy']=extinction_balance(trio,1.,33.,pol)
    # an inclusion of the host's own material is invisible; an empty body too
    host=[dict(c=(.1,.02),a=.2,eps=3-.1j,mu=1.2)];same=[dict(host[0],inside=[dict(c=(.17,-.03),a=.07,eps=3-.1j,mu=1.2)])]
    out[pol,'invisible inclusion']=r(F(same),F(host));out[pol,'air body']=float(abs(F([dict(c=(0,.1),a=.2,eps=1.)])).max())
    # concentric layers and a very conducting cylinder tend to the impedance and PEC limits
    out[pol,'ibc zs->0 against pec']=r(F([dict(c=(0,0),a=.2,kind='ibc',zs=1e-7)]),F([dict(c=(0,0),a=.2,kind='pec')]))
    e=3-2000j;m=1.;zs=ETA/np.sqrt(e)          # good conductor: Leontovich error is of order skin depth / radius
    out[pol,'impedance against lossy metal']=r(F([dict(c=(0,0),a=.2,kind='ibc',zs=zs)],40),F([dict(c=(0,0),a=.2,eps=e)],40))
# PEC circle against the textbook sum from separate real J and Y routines
x=2*np.pi*1e9/C0*.2;n=np.arange(40);w=np.where(n==0,1,2)*(-1.)**n
s={'HH':-special.jv(n,x)/(special.jv(n,x)-1j*special.yv(n,x)),'VV':-special.jvp(n,x)/(special.jvp(n,x)-1j*special.yvp(n,x))}
for p in s:out[p,'PEC, textbook']=float(abs(-4j*np.sum(w*s[p])/fields([dict(c=(0,0),a=.2,kind='pec')],1.,[12.],p)[0]-1))
for k_,v in out.items():
    if v is not None:print(k_[0],k_[1],'%.3e'%v if k_[1]!='energy lossy' else round(v,4))
