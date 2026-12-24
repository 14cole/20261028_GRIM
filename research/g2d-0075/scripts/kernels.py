"""kernels.py PART: the new kernels and the retained Python path against independent references.

waves     y_n(x) = n! (2/x)^n J_n(x) from its exact power series in rational arithmetic
gauss     the eight-point contraction from its definition in 80-bit arithmetic
shared    the endpoint rule: the same discrete nodes, each kernel summed in 80-bit arithmetic from the definition
Run with PYTHONPATH set to the candidate tree."""
import sys,json
from fractions import Fraction as Fr
from unittest.mock import patch
from types import SimpleNamespace as NS
import numpy as np
from ghost_backend.compressed import nested
from ghost_backend.twod import polynomial_quadrature as pq
from ghost_backend.twod.assembly.native import construction as nat
L,CL=np.longdouble,np.clongdouble
def exact_wave(x,ns):
    re,im=Fr(x.real),Fr(x.imag);a,b=-(re*re-im*im)/4,-(re*im)/2;out=[];S=2**300
    cut=lambda v:Fr(round(v*S),S)
    for n in ns:
        tr,ti,sr,si=Fr(1),Fr(0),Fr(1),Fr(0);k=0
        while True:
            k+=1;d=k*(n+k);tr,ti=cut((tr*a-ti*b)/d),cut((tr*b+ti*a)/d);sr+=tr;si+=ti
            if k>abs(x)**2/4/(n+1) and abs(tr)+abs(ti)<Fr(1,10**40):break
        out.append(complex(float(sr),float(si)))
    return np.array(out)
def waves():
    rows=[];rng=np.random.default_rng(75)
    for m in(1,2,36,39,40,62,63,64,65,103,104,127,128,129,191,192,260):
        for size in(1e-9,.03,1.,7.,25.,60.):
            for turn in(0.,-.02,-.4,-1.2,-1.5707):
                x=size*np.r_[1.,.97,.31,rng.random(2),0.]*np.exp(1j*turn);x=x.real if turn==0 else x
                used=nat.recurrence(np.ascontiguousarray(-(np.asarray(x)/2)**2,complex),m,m+25) is not None
                y=nested.regular(x,m)
                with patch.object(nat,'recurrence',return_value=None):p=nested.regular(x,m)
                ns=sorted({0,1,m//2,max(m-1,0),m,min(63,m),min(64,m),min(65,m)});t=np.array([exact_wave(complex(v),ns) for v in np.asarray(x)[:4]]).T
                floor=np.maximum(abs(t),abs(t).max(1,keepdims=True)*1e-300);amp=np.exp(abs(np.imag(np.asarray(x)[:4])))[None]
                rows.append((float((abs(y[ns][:,:4]-t)/np.maximum(floor,1e-3/np.maximum(1,1))).max()),float((abs(p[ns][:,:4]-t)/np.maximum(floor,1e-3)).max()),float(abs(y-p).max()/abs(p).max()),used,m,size,turn))
    print('waves cases',len(rows),'native used',sum(r[3] for r in rows))
    for i,n in((0,'native error'),(1,'python error'),(2,'native-python')):print(' ',n,'worst',['%.2e'%r[i]+' m=%d |x|=%g turn=%g'%r[4:] for r in sorted(rows,key=lambda r:-r[i])[:3]])
    print('  native worse than twice python by >1e-15:',sum(r[0]>2*r[1]+1e-15 for r in rows))
def gauss():
    rng=np.random.default_rng(76);w=[]
    for trial in range(60):
        n,e,m=int(rng.integers(1,9)),int(rng.integers(1,40)),int(rng.integers(1,150));z=(rng.random(8*n)*np.exp(2j*np.pi*rng.random(8*n)));y=nested.regular((rng.random()*20*np.exp(-1j*rng.random()))*abs(z),m)
        ix=rng.integers(0,n,e,dtype=np.int64);W=rng.standard_normal((e,8))*10.**rng.integers(-8,3,(e,1));g=nat.moments(z,y,ix,W,m+1);assert g is not None
        up=np.ones((m+1,8*n),CL)
        for i in range(1,m+1):up[i]=up[i-1]*z
        for s,G in((up,g[0]),(up.conj(),g[1])):
            v=(s*y).reshape(m+1,n,8)[:,ix];T=np.einsum('oeg,eg->eo',v,W.astype(L));w.append(float((abs(G-T)/np.einsum('oeg,eg->eo',abs(v),abs(W)).clip(1e-300)).max()))
    print('gauss 60 random contractions: worst error relative to summed magnitudes %.2e'%max(w))
E1=L('0.57721566490153286060651209008240243104')
def truth(k,do,ds,normal,rev,obs,order):
    """The Duffy rule of the reference path, from the definition G=(i/4)H0^(2), in 80-bit arithmetic."""
    from ghost_backend.twod.operators import _get_quadrature
    t,w=(np.asarray(v,L) for v in _get_quadrature(order));u=t**4;wu=4*t**3*w;out=np.zeros((2,4,4),CL);size=L(0);kk=CL(k);two_pi=2*np.pi*L(1) if False else 8*np.arctan(L(1))
    for half in(0,1):
        U,V=np.meshgrid(u,t,indexing='ij');W=np.multiply.outer(wu,w)*U;x,y=(U*V,U) if half else (U,U*V)
        dx,dy=x*L(do[0])-y*L(ds[0]),x*L(do[1])-y*L(ds[1]);r=np.sqrt(dx*dx+dy*dy);q=-(kk*r/2)**2;lg=np.log(r)+np.log(abs(kk)/2)+1j*np.arctan2(L(k.imag),L(k.real))+E1
        j=np.zeros_like(q);dj=np.zeros_like(q);s=np.zeros_like(q);dsum=np.zeros_like(q);c=np.ones_like(q);H=L(0)
        for m in range(26):
            if m:c=c*q/L(m*m);H+=1/L(m)
            j+=c;dj+=2*m*c;s+=c*(lg-H);dsum+=2*m*c*(lg-H)+c
        G=s/two_pi+1j*j/4;D=(dsum/two_pi+1j*dj/4)/r        # radial derivative
        P=(dx*L(normal[0])+dy*L(normal[1]))/r*(1 if obs else -1);size+=(W*abs(D)).sum();bx,by=(1-x if rev[0] else x),(1-y if rev[1] else y)
        for a in range(4):
            for b in range(4):out[0,a,b]+=(W*G*bx**a*by**b).sum();out[1,a,b]+=(W*D*P*bx**a*by**b).sum()
    return out,float(size)
def shared(trials=900):
    rng=np.random.default_rng(77);rows=[];kinds={}
    def el(at,vec,first):
        a,b=(at,at+vec) if first else (at+vec,at);d=b-a;l=np.hypot(*d);return NS(p0=a,p1=b,length=l,panel_index=1,node_ids=(0,1,2,3),normal=np.array([-d[1],d[0]])/l)
    for i in range(trials):
        l1=10.**rng.uniform(-6,0);l2=l1*10.**rng.uniform(*((-.5,.5) if i%5 else (-5,5)))
        gap=[np.pi,rng.uniform(1.,np.pi),np.pi-10.**rng.uniform(-9,-1),rng.uniform(1e-6,1.)][i%4]*rng.choice([-1,1]);th=rng.uniform(0,2*np.pi)
        v1,v2=l1*np.array([np.cos(th),np.sin(th)]),l2*np.array([np.cos(th+gap),np.sin(th+gap)]);reach=max(l1,l2,np.hypot(*(v1-v2)))
        z=[2*(1-1e-9),2*10.**rng.uniform(-6,0),2.0001][int(rng.integers(0,3))];k=complex(z/reach*np.exp(-1j*rng.choice([0.,.01,.8,1.55])));at=np.zeros(2) if i%3 else rng.uniform(-50,50,2)*l1
        f,s=bool(rng.integers(2)),bool(rng.integers(2));obs=bool(rng.integers(2));order=int(rng.choice([4,12,20,36,64]));pair=[(el(at,v1,f),el(at,v2,s))]
        if k.real<=0:continue
        args=(None,None,k,obs,order,'shared',(f,s),None,pq._PairGeometry(pair),np.arange(1),np.array([[0.,1.,0.,1.]]));seen=[]
        def watch(*a):r=nat_shared(*a);seen.append(r is not None);return r
        nat_shared=nat.shared.__wrapped__ if hasattr(nat.shared,'__wrapped__') else REAL
        with patch.object(nat,'shared',watch):y=pq._evaluate_chunk(*args)
        with patch.object(nat,'shared',return_value=None):p=pq._evaluate_chunk(*args)
        way='native' if seen and seen[0] else 'refused' if seen else 'graded';kinds[way]=kinds.get(way,0)+1
        if way!='native':assert np.array_equal(y,p);continue
        g=pair[0];do=(g[0].p1-g[0].p0)*(1 if f else -1);ds=(g[1].p1-g[1].p0)*(1 if s else -1);n=(g[0] if obs else g[1]).normal
        T,size=truth(k,do,ds,n,(not f,not s),obs,order);T=T*g[0].length*g[1].length;size*=g[0].length*g[1].length;e=lambda v,b:float(abs(v[0,b]-T[b]).max()/(size if b else abs(T[b]).max()))
        rows.append((e(y,0),e(p,0),e(y,1),e(p,1),abs(gap),l2/l1,k,order,z,float(abs(T[1]).max()/abs(T[0]).max()) ))
    print('shared routes',kinds)
    for i,nme in enumerate(('S native','S python','D native','D python')):
        print(' ',nme,'worst',[('%.1e'%r[i],'angle %.2g ratio %.2g order %d kr %.3g arg %.2f'%(r[4],r[5],r[7],r[8],np.angle(r[6]))) for r in sorted(rows,key=lambda r:-r[i])[:3]],'median %.1e'%np.median([r[i] for r in rows]))
    print('  native worse than 3x python and >1e-13: S',sum(r[0]>max(3*r[1],1e-13) for r in rows),'D',sum(r[2]>max(3*r[3],1e-13) for r in rows))
REAL=nat.shared
if __name__=='__main__':{'waves':waves,'gauss':gauss,'shared':shared}[sys.argv[1]]()
