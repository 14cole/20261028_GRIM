from compare import *
import sys
damage='damage' in sys.argv
pre='fault' if damage else 'law'
def check(label,r,base,transform=lambda x:x,swap=False):
    if r and base:
        for pol in ('HH','VV'):
            a=field(r,pol)
            b=transform(field(base,pol if not swap else ('HH' if pol=='VV' else 'VV')))
            print(label,pol,'peak relative',abs(a-b).max()/abs(b).max())
def make(label,items,angles=inc,**kw):
    return run(pre+label,geo(items,-64,**kw),mono,angles)
def unit(a):
    t=np.deg2rad(a)
    return np.c_[cos(t),sin(t)]
p=cases['random7'][0][-1]
base=make('base',[pec(p)])
shift=np.array([.23,-.119])
check('shift',make('shift',[pec(p+shift)]),base,lambda f:f*exp(2j*k*(unit(inc)@shift)))
if damage:
    for j,pol in enumerate(('HH','VV')):
        z=ref('random7',j,'m')
        print('FEM',pol,abs(field(base,pol)-z).max()/abs(z).max())
    sys.exit()
check('rotate',make('rotate',[pec(p@unit(np.array([41,131])))],inc+41),base)
check('reflect',make('reflect',[pec(p[::-1]*[1,-1])],-inc),base)
check('inches',run('lawinch',geo([pec(p)],-64,scale=1/.0254),units='inches'),base)
check('duality',make('dual',cases['bulk'],mat={1:'1.12 -0.02 2.4 -0.09'}),read('mbulk')['result'],swap=True)
check('split',make('split',[(1,2,0,0,np.array([[-.06,0],[-.02,0],[.06,0]]))]),read('msheet2')['result'])
check('inches_strip',run('lawstrip',geo(strip,-64,scale=1/.0254),units='inches'),read('mthin')['result'])
for key,items,m in [('air',strip,3),('vacuum',cases['bulk'],1)]:
    r=make(key,items,mat={m:'1 0 1 0'})
    if r: print(key,[abs(field(r,p)).max() for p in ['HH','VV']])
for name in cases:
    d=read('b'+name)
    if 'result' not in d: continue
    for pol in ['HH','VV']:
        a=field(d['result'],pol).reshape(3,-1)[:,:3]
        print('reciprocity',name,pol,abs(a-a.T).max()/abs(a).max())
for n in [-64,-128]:
    r=run('energy'+str(n),geo([pec(p)],n),bi,[17.],17+np.arange(72)*5.)
    for pol in ['HH','VV']:
        x=field(r,pol)/(-np.sqrt(2*k)*(1+1j))
        sca=np.mean(abs(x)**2)
        ext=-2/np.sqrt(k)*(x[36]*exp(-1j*pi/4)).real
        print('power',n,pol,sca,ext,abs(sca-ext)/sca)
