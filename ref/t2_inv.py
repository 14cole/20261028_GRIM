from t2 import *
# Rigorous bound for alternative last-layer grid thickness. At a single
# thickness (shared d) the short-backed normalized admittance is -i v/u.
# Interval propagation and subdivision prove a passing alternative.
def enclosure(c):
    g=I(['376.73031','376.73032'])/I(c['R'])
    todo=[(I('.944999999999').a,I('1.055000000001').b)]
    count=0
    worst=-100.
    while todo:
        a,b=todo.pop()
        count+=1
        u,v=I(0),I(1)
        for d,e,m,l in reversed(c['layers']):
            z=iv.sqrt(I(m)/I(e))
            alpha=2*iv.pi*I(F)*10**9*I('0.0254')/C*I(d)*I([a,b])*iv.sqrt(I(e)*I(m))
            u,v=u*iv.cos(alpha)+z*v*iv.sin(alpha),v*iv.cos(alpha)-u/z*iv.sin(alpha)
        radius=(v/u)**2
        bound=10*iv.log10(((1-g)**2+radius.b)/((1+g)**2+radius.b)) if radius.b<1e4 else I(0)
        if bound.b < -16.:
            worst=max(worst,float(bound.b))
        else:
            mid=((a+b)/2).a
            assert count<4000 and (b-a)>1e-8
            todo.extend([(a,mid),(mid,b)])
    return worst,count
def checks():
    for n in (4,5):
        for R,fac in itertools.product((335.,375.,415.),(.5,1.,1.5)):
            lay=mirror(n,.97193,4)
            lay[-1][0]*=fac
            c=dict(n=n,R=R,layers=lay,tol=[.055,0,0],GHz=[F],shift=.97193,fac=fac)
            p=np.linspace(.945,1.055,10001)
            y=db(response(c,np.stack([p,p*0+1,p*0+1]),F))
            c.update(dense_max=float(y.max()),at=float(p[y.argmax()]))
            if fac==1.:
                c.update(root=ivshort(c),db=0.)
            else:
                c.update(cert=enclosure(c))
            print(n,R,fac,c['dense_max'],c.get('cert'),flush=True)
            yield c
if __name__=='__main__':
    Path('cases/t2_inv.json').write_text(json.dumps(list(checks()),indent=1)+'\n')
