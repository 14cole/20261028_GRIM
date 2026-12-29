"""dbg5.py TREE: why a rocket with fins of their own is refused that is taken without them"""
import genc,gen,inspect
from bod import *
s=inspect.getsource(rb.find_round_body)
a="""        usual = np.bincount([len(each) for each, _ in tried]).argmax()
"""; assert a in s
s=s.replace(a,a+"""            print('   least',least,'axis',np.round(near[0],7),'foot mm',np.round(1e3*size*near[1],3),'solids per cut',[len(each) for each,_ in tried],'joined',[int(_joined(each,least) is not None) for each,_ in tried])
""")
exec(compile(s,'x','exec'),vars(rb))

src=open(__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/gen.py').read()
def moved(mod,seed):
    """the mesh as the random run had it: the same numbers in the same order"""
    got={}; real=mod.judge
    def keep(name,parts,say=True,move=None,**k): got.update(parts=parts,move=move); return dict(name=name,said='x')
    return got,keep
def ok(name,T,M,mv):
    X=T@M.T+mv; print(name,len(T),'triangles')
    try: b=rb.find_round_body(MeshShape(np.asarray(X,np.float32).astype(float)).triangles); print('   taken, radius %.2f'%(1e3*b.outline[:,0].max()),flush=True)
    except rb.PartsApart as e: print('   REFUSED',flush=True)
for mod,seed in ((genc,320),(gen,105)):
    rng=np.random.default_rng(seed); parts,said,L=mod.rocket(rng); way=int(rng.integers(3)); q=rng.normal(size=4); q/=np.linalg.norm(q); w,x,y,z=q; M={0:np.eye(3),1:np.array([[0,0,1.],[1,0,0],[0,1,0]]),2:np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])}[way]; mv=rng.uniform(-3,3,3)*L*(rng.random()<.5)
    T=np.concatenate([p[1] for p in parts]); o=np.concatenate([p[1] for p in parts if p[0]!='fin']); print(seed,'moved by',np.round(mv,3))
    ok('with all',T,M,mv); ok('without fins',o,M,mv); ok('turned only',T,M,0*mv); ok('moved only',T,np.eye(3),mv)
