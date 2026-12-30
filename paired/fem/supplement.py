from collect import *
import sem
from importlib.util import spec_from_file_location,module_from_spec
def dense(job=('A',3.)):
    deg=np.arange(361)/2
    out=[]
    for code in [54,64]:
        dst=path/(f'{job[0]}_{job[1]:g}_{code}_half.npz')
        if not dst.exists():np.savez(dst,**compute(cases[job[0]],job[1],code//10,code%10,deg))
        with np.load(dst) as d:
            out.append(d['filled'])
            std=np.load(filename(job,code))['filled']
            print('half vs 5deg',code,stats(d['filled'][:,::10],std))
    print('half step last change',stats(*out))
def limits():
    spec=spec_from_file_location('independent',here.parents[1]/'weak/reference.py')
    ref=module_from_spec(spec);spec.loader.exec_module(ref)
    W,H=cases['B'][:2]
    corners=.0005*np.array([[-W,-H],[-W,H],[W,H],[W,-H],[-W,-H]])
    ref.LOOK=ref.LOOK[:,::10]
    a,b=[-ref.polygon(corners,n,l)[::-1]*2*np.sqrt(ref.K) for n,l in [(8,8),(12,10)]]
    result=np.load(filename(('B',1.),64))['plain']
    print('B1 boundary last change',stats(a,b))
    E=np.max(abs(result-b),axis=1)/np.max(abs(b),axis=1)
    print('B1 plain vs weak polygon',E)
    assert E.max()<.002
    y=np.load(filename(('D',3.),64))
    exact=np.load(here.parents[1]/'plane/seam0.0005.npy')[-1]
    ph=-exact[0]
    delta=exact[0]-exact[1]
    hh=y['empty'][0,:19]
    print('D3 plain HH vs exterior',max(abs(ph-y['plain'][0,:19]))/max(abs(ph)))
    print('D3 empty HH vs exterior',max(abs(hh-delta))/max(abs(delta)),max(abs(20*np.log10(abs(hh/delta)))))
    assert max(abs(20*np.log10(abs(hh/delta))))<.1
    print('D3 filled mirror',stats(y['filled'][:,::-1],y['filled']))
    print('1% fault',max(abs(1.01*hh-delta))/max(abs(delta)))
    assert max(abs(1.01*hh-delta))/max(abs(delta))>.005
    d=cases['A'].copy();d[:5]=np.array(d[:5])*.001
    u=compute(d,3000.,5,4)
    v=np.load(filename(('A',3.),54))
    print('A3 scaled units',stats(u['filled'],v['filled']))
def stable(tag='D',p=6,l=4):
    # Rotate the semi-infinite rays at the metal edges instead of a smoothly varying scale.
    orig=sem.axes
    def rotate(d,f,order,lev):
        k,x,y,z,mx,my,ids=orig(d,f,order,lev)
        a=1-1j
        w=2*np.pi/k
        ze=graded((2+.16*lev)*w,.18*w,.045*w*.25**lev)
        z=Axis(ze,order)
        z.K=z.K/a
        z.m=z.m*a
        z.P=z.P*np.sqrt(a)
        z.F=z.F/(a*np.sqrt(a))
        z.lam=z.lam/(a*a)
        return k,x,y,z,mx,my,ids
    sem.axes=rotate
    try:q=compute(cases[tag],3.,p,l)
    finally:sem.axes=orig
    np.savez(path/f'{tag}_3_{p}{l}_rotate.npz',**q)
    v=np.load(filename((tag,3.),p*10+l))
    for key in ['plain','filled']:
        print(tag,p,l,key,'variable-constant',stats(v[key],q[key]))
if __name__=='__main__':
    dense();limits()
    for tag in 'ADE':stable(tag)
