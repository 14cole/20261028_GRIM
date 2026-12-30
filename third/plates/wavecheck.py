"""One selected blinded return, a held-out plate and an extra fitted phase."""
from hidden import *
def run(name='regular',n=physical,p=1,amplitude=-.50):
    radii=sets[name]
    pol='VV'
    b,adm=front(radii,pol)
    wave=np.exp(-2j*K*n*(radii-radii[0]))*(radii[0]/radii)**p
    z=b+amplitude*wave[:,None]
    y,m=ft.endless_skin(z,radii,K,angles,adm)
    mis=np.linalg.norm(m[check])/np.linalg.norm(y[check])
    clean,mc=ft.endless_skin(b,radii,K,angles,adm)
    assert abs(clean-1).max()<1.e-9 and mc.max()<1.e-9
    x=np.array([2.16+size])
    h,_=front(x,pol)
    held=h+amplitude*np.exp(-2j*K*n*(x-radii[0]))*(radii[0]/x)**p
    held_err=np.linalg.norm((held-h*y)[:,check])/np.linalg.norm(h[:,check])
    # Estimate the unobserved amplitude simultaneously with the direct return.
    # This ideal correction knows the physical mode, spreading and phase law.
    corrected=[];condition=[]
    for j in range(len(angles)):
        A=np.stack((b[:,j],wave),axis=1)
        condition.append(np.linalg.cond(A))
        corrected.append(np.linalg.lstsq(A,z[:,j],rcond=None)[0][0])
    corr=abs(np.array(corrected)-1).max()
    assert corr<1e-10
    print(name,'mode',n,'spread',p,'amplitude',amplitude,'misfit',mis,'limit',limit,'held rel',held_err,'exact-phase error',corr,'max cond',max(condition))
    for t in (1,15,45,71,75):
        print(t,abs(y[t]),20*np.log10(abs(y[t])),100*abs(abs(y[t])-1))
    return mis,20*np.log10(abs(y))
def aggregate():
    from collections import Counter
    with (root/'synthetic.csv').open() as src:
        data=list(csv.DictReader(src))
    for scheme in sets:
        for pol in ('VV','HH'):
            rows=[r for r in data if r['radii']==scheme and r['channel']==pol]
            state=Counter((r['accepted']=='True',int(r['nbad'])>0) for r in rows)
            print(scheme,pol,'(accepted, miss)',dict(state))
            print('false passes by amplitude',Counter(float(r['strength']) for r in rows if r['accepted']=='True' and int(r['nbad'])>0))
if __name__=='__main__':
    m,v=run()
    assert m<limit and v[45]<-3
    m2,v2=run('uneven')
    assert m2>limit or np.max(abs(v2))<=3
    run(p=0,amplitude=-.30)
    aggregate()
