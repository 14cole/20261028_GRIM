"""Independent quadrilateral controls for a 66 inch hull with four fin drawings."""
from pathlib import Path
from contextlib import ExitStack
from unittest.mock import patch
import inspect,sys
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'PO_REVIEW_15/R2'))
import model,connected
from model import stream,mesh
# Coordinates through offset are the original 24 mm fixture lengths.
# Thickness is a physical length. The first entry is the azimuth in degrees.
DRAWINGS={'D':(12.,.019,.005,.024,.0005,.0048),
          'S':(12.,.0195,.005,.024,.0005,.0048),
          'O':(12.,.019,.005,.024,.00075,.0048),
          'K':(12.,.019,.005,.0245,.0005,.0048)}
GRIDS={'a':(20,8,28),'b':(24,16,40)}
RUNS=['D5','D3','D7','S5','O5','K5']
R=.1016
TIP=1.6764
START=1.270
NOSE=.4064
RULE=(2,4,6)
def skin(z):
    z=np.asarray(z)
    rho=(R**2+NOSE**2)/(2*R)
    return np.where(z<=.254,R*(2+z/.254)/3,
        np.maximum(0.,R+np.sqrt(rho*rho-np.maximum(0.,z-START)**2)-rho))

def profile(n,compact=False):
    assert not compact
    def seg(x,y):return np.linspace(x,y,round((y-x)*n/.1524)+1)[:-1]
    disk=seg(0.,2*R/3)
    tail=seg(0.,.0508)
    z=np.r_[tail,np.linspace(.0508,.2032,n+1)[:-1],seg(.2032,.254),
            seg(.254,START),seg(START,TIP),TIP]
    r=skin(z)
    r[-1]=0.
    return np.stack([np.r_[disk,r],np.r_[disk*0,z]],axis=1),len(disk)+len(tail)

def geometry(tag):
    assert tag[:2] in RUNS and tag[-1] in GRIDS
    n,s,f=GRIDS[tag[-1]]
    old='(12.,.018,.004,.022,0.,.005)'
    src=inspect.getsource(mesh.make)
    assert src.count(old)==1
    scope={}
    exec(src.replace(old,repr(DRAWINGS[tag[0]])),vars(mesh),scope)
    with patch.object(mesh,'profile',profile),patch.object(mesh,'skin',skin),patch.object(mesh,'make',scope['make']):
        return stream.make(n,s,f)

def sites(name):
    # Preserve the fractional length and radial position of the R18 body sites.
    assert name!='compact'
    pts=[]
    for count,frac,shift in [(8,.59,.5),(16,.78,.37),(31,.47,.21)]:
        z=(.022+2.31*(np.arange(count)+shift)/count)*(TIP/2.4384)
        for u,v in zip(skin(z)*frac,z):
            a=np.deg2rad((12+len(pts)*137.50776405)%90)
            pts.append([u*np.cos(a),u*np.sin(a),v])
    z=np.array(pts)
    c,s=np.cos(np.pi/12),np.sin(np.pi/12)
    return np.vstack([z[:24],z[:24]@np.array([[c,s,0],[-s,c,0],[0,0,1]]),z[24:]]),48

class Buffer:
    """Keep each grid as a pair of full precision arrays."""
    def open(self,mode):return self
    def __enter__(self):return self
    def __exit__(self,*exc):return False
    def truncate(self,size):
        self.size=size
        self.data={}
    def seek(self,i,j):
        assert (i,j)==(0,2)
        return self.size

class Work:
    def __init__(self,folder):
        self.folder=folder
        self.files={k:Buffer() for k in ['wall','cross']}
    def __truediv__(self,part):
        return self.files[part] if part in self.files else self.folder/part
    @staticmethod
    def slab(f,shape,mode,j):
        assert (j+1)*np.prod(shape)*16<=f.size
        if j not in f.data:
            assert mode=='r+'
            f.data[j]=np.zeros(shape,complex)
        assert f.data[j].shape==shape
        return f.data[j]

def ram_solver():
    # The arm cross block may be smaller than the data for back
    # substitution on the coarse grid. Drop one block when consumed.
    src=inspect.getsource(connected.run)
    i=src.index('        # Once the two reciprocal products')
    j=src.index('    def project(',i)
    local={}
    exec(src[:i]+"""
        del cross.data[m%M]
        cache[m%M]=(x,y,U)
    def take(cross,m):
        return cache.pop(m)
"""+src[j:],vars(connected),local)
    return local['run']

def execute(folder,tag):
    case,f,grid=tag
    n,s,front=GRIDS[grid]
    work=Work(folder)
    mhz=float(f)*1000
    raw=connected.kernel
    regular=connected.constrain
    output=np.savez_compressed
    store={}
    def probe(work,p,i,k,loc,n=5,dipole=False):
        # Raise the quadrature order on the near-face probes where the
        # parent cells are wider than on the original 10 GHz drawing.
        return raw(work,p,i,k,loc,{16:28,22:36}.get(n,n),dipole)
    def record(*args):
        result=regular(*args)
        store['left_E']=result[2][[0,2],:,:255].copy()
        return result
    def save(dest,**z):
        assert dest==model.HERE.parent/'R5/standard.npz'
        assert z['root_edges']==8*(n+1) and z['MHz']==mhz
        z.update(name=tag,case=case,grid=grid,forward=front,chord=n,
                 matrix_RAM=True,**store)
        output(HERE/(tag+'.npz'),**z)
    with ExitStack() as stack:
        stack.enter_context(patch.dict(model.sets,standard=('A',mhz,RULE,s)))
        stack.enter_context(patch.object(stream,'slab',Work.slab))
        for subject in [model,connected]:
            stack.enter_context(patch.object(subject,'vehicle',lambda _:geometry(tag)))
        stack.enter_context(patch.object(connected,'locations',sites))
        stack.enter_context(patch.object(connected,'kernel',probe))
        stack.enter_context(patch.object(connected,'constrain',record))
        stack.enter_context(patch.object(np,'savez_compressed',save))
        model.build(work,'standard')
        solve=ram_solver()
        solve(work,'standard')

if __name__=='__main__':execute(Path(sys.argv[1]),sys.argv[2])
