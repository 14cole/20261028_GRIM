"""Certified maximum over shared scales for a class of lossy multilayers.
Thickness ratio t and real electric/magnetic multipliers a,b are independent.
For equal electric and magnetic loss tangent in each layer, all phases scale
by u=t*sqrt(a*b), and normalized input admittance by h=sqrt(a/b). Only an
optional front sheet is allowed. Work at one normal-incidence frequency.
"""
from t2 import *
import heapq,time
def maxiv(xs):
    return I([max(q.a for q in xs),max(q.b for q in xs)])
def miniv(xs):
    return I([min(q.a for q in xs),min(q.b for q in xs)])
def certify_joint(j,eps='0.035',cap=3000,travelling=False):
    t,a,b=map(I,j['tol'])
    assert max(j['tol'])<1 and min(j['tol'])>=0
    tl,th,al,ah,bl,bh=1-t,1+t,1-a,1+a,1-b,1+b
    u0=tl*iv.sqrt(al*bl)
    u1=th*iv.sqrt(ah*bh)
    c=I(['376.73031','376.73032'])/I(j['R']) if j['R'] else I(0)
    const=[]
    for d,e,m,l in reversed(j['layers']):
        assert min(d,e,m)>0 and l>=0
        const.append((iv.sqrt(I(m)/I(e)),2*iv.pi*I(j['GHz'][0])*10**9*I('.0254')/C*I(d)*iv.sqrt(I(m)*I(e)),I(l)))
    def bounds(u):
        # The feasible t interval is the intersection of [tl,th],
        # [u*h/ah,u*h/al] and [u/(h*bh),u/(h*bl)].
        hlo=maxiv([iv.sqrt(al/bh),u/(th*bh),al*tl/u])
        hhi=miniv([iv.sqrt(ah/bl),u/(tl*bl),ah*th/u])
        if travelling:
            # Independent travelling-wave formulation. The interval denominator
            # can include zero even when the true one is finite. Fall back to
            # passivity and bisect such a cell.
            r=iv.mpc(-1)
            old=None
            for z,k,l in const:
                if old is not None:
                    g=(old-z)/(old+z)
                    den=1+r*g
                    if den.real.a<=0<=den.real.b and den.imag.a<=0<=den.imag.b:
                        return I([0,1])
                    r=(r+g)/den
                x=2*k*u
                r=r*iv.mpc(iv.cos(x),-iv.sin(x))*iv.exp(-l*x)
                old=z
            E,H=(1+r)*old,1-r
        else:
            E,H=iv.mpc(0),iv.mpc(1)
            for z,k,l in const:
                x=k*u
                p=iv.exp(x*l)
                cs,sn=iv.cos(x),iv.sin(x)
                A=iv.mpc(cs*(p+1/p)/2,sn*(p-1/p)/2)
                B=iv.mpc(cs*(p-1/p)/2,sn*(p+1/p)/2)
                E,H=A*E+z*B*H,A*H+B*E/z
        norm=lambda x:x.real**2+x.imag**2
        # For Y=H/E passive, reflection magnitude at fixed u attains
        # its maximum at an h endpoint. The derivative of absorbed power
        # has sign Re(Y)*(1-c*c)-2*c*h*|Y|²-Re(Y)*h²*|Y|², decreasing.
        def power(h):
            v=H*h+E*c
            n,d=norm(E-v),norm(E+v)
            if d.a<=0:return I([0,1])
            return n/d
        return maxiv([power(hlo),power(hhi)])
    lower=I(0)
    queue=[]
    count=0
    def add(lo,hi):
        nonlocal lower,count
        count+=1
        mid=((lo+hi)/2).a
        if mid>=u0.b and mid<=u1.a:lower=max(lower,bounds(mid).a)
        up=min(I(1),bounds(I([lo,hi])).b)
        heapq.heappush(queue,(-float(up),count,lo,hi,up))
    add(u0.a,u1.b)
    while count<cap:
        # Heap keys are floating estimates. Check all exact upper endpoints.
        if queue[0][4] <= lower*iv.power(10,I(eps)/10).a:
            upper=max(k[4] for k in queue)
            if upper<=lower*iv.power(10,I(eps)/10).a:
                return [float((10*iv.log10(lower)).a)-1e-8,float((10*iv.log10(upper)).b)+1e-8,count]
        _,_,lo,hi,_=heapq.heappop(queue)
        mid=((lo+hi)/2).a
        add(lo,mid)
        add(mid,hi)
    return None
if __name__=='__main__':
    out=[]
    j=json.load(open('cases/t2_loss.json'))[0]
    tasks=[('joint',j['layers'],391.,[.06,.021,.018]),
           ('damped',[[.046,3,1,.055],[.142,11,2.1,.093],[.081,2,1,.13]],None,[.15,.09,.05]),
           ('near_match',[[.27,4,4,.53],[.45,2.3,2.3,.49]],None,[.095,.12,.12])]
    for name,layers,R,tol in tasks:
        j=dict(name=name,layers=layers,R=R,tol=tol,GHz=[F])
        tm=time.process_time()
        res=certify_joint(j,travelling=name=="near_match")
        print(name,res,round(time.process_time()-tm,3),flush=True)
        if res is not None:
            j.update(lower=res[0],upper=res[1],boxes=res[2])
            identity(j)
            # Independent feasible witness using direct two-field propagation.
            j['seed_db']=float(db(response(j,[.97335 if name=='joint' else 1.,1,1],F)))
            assert j['seed_db']<=j['upper']
            if name=='joint':
                # Adjust thickness so all layers remain quarter waves while
                # decreasing h. This is a checkable witness, not the proof.
                a,b=1-j['tol'][1],1+j['tol'][2]
                q=[.97335/np.sqrt(a*b),a,b]
                assert abs(q[0]-1)<tol[0]
                j.update(scales=q,point_db=float(db(response(j,q,F))))
            else:
                j.update(optimize(j))
                assert j['lower']-.04<=j['db']<=j['upper']
            print(name,j['scales'],j.get('point_db',j.get('db')),flush=True)
            out.append(j)
    Path('cases/t2_joint.json').write_text(json.dumps(out,indent=1))
