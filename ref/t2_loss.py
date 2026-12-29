from t2 import *
def cert_loss(c):
    assert c['tol'][1:]==[0,0]
    constants=[]
    for d,e,m,l in reversed(c['layers']):
        z=iv.sqrt(I(m)/I(e))
        a=2*iv.pi*I(F)*10**9*I('0.0254')/C*I(d)*iv.sqrt(I(e)*I(m))
        constants.append((z,a,I(l)))
    def power(x):
        u,v=iv.mpc(0),iv.mpc(1)
        for z,a,l in constants:
            p=iv.exp(a*x*l)
            c1,s1=iv.cos(a*x),iv.sin(a*x)
            co=iv.mpc(c1*(p+1/p)/2,s1*(p-1/p)/2)
            js=iv.mpc(c1*(p-1/p)/2,s1*(p+1/p)/2)
            u,v=u*co+js*z*v,v*co+js/z*u
        v+=u*I(['376.73031','376.73032'])/I(c['R'])
        norm=lambda z:z.real**2+z.imag**2
        return norm(u-v)/norm(u+v)
    lo=(10*iv.log10(power(I(c['shift'])))).a
    threshold=iv.power(10,(lo+I('.02'))/10).a
    todo=[((1-I(c['tol'][0])).a,(1+I(c['tol'][0])).b)]
    count=0
    while todo:
        a,b=todo.pop()
        count+=1
        if power(I([a,b])).b>threshold:
            mid=((a+b)/2).a
            assert count<5000 and mid>a and mid<b
            todo.extend([(a,mid),(mid,b)])
    return dict(lower=float(lo)-1e-8,upper=float(lo)+.02000001,boxes=count)
if __name__=='__main__':
    j=next(j for j in json.loads(Path('cases/t2.json').read_text()) if j['name']=='M1')
    j={k:v for k,v in j.items() if k not in ('root','lower','upper','nominal')}
    j['name']='Finite'
    for lay in j['layers']:lay[-1]=1e-5
    print('independent witness',db(response(j,[j['shift'],1,1],F)),flush=True)
    j.update(cert_loss(j))
    print(j,flush=True)
    Path('cases/t2_loss.json').write_text(json.dumps([j],indent=1)+'\n')
