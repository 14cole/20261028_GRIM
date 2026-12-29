"""A narrow in-memory prototype for one flat HEX8 and a three-corner patch.
Does not touch the checkout. Overlaps or nonplanar faces need separate rules."""
from half_face import *
from GRIM_Backend.geometry import exodus as ex
from unittest.mock import patch
import inspect

def subtile(groups):
    one=[sides[0] for _,n,sides,solid in groups if not solid and n==3 and len(sides)==1]
    if len(one)!=1:return groups
    shell=set(one[0])
    revised=[]
    for block,n,sides,solid in groups:
        if n!=4 or not solid or len(sides)!=1 or not shell.issubset(sides[0]):
            revised.append((block,n,sides,solid))
            continue
        row=sides[0]
        assert len(row)==4 and len(set(row))==4
        miss=next(i for i,key in enumerate(row) if key not in shell)
        span=np.roll(row,-miss)
        tris=span[np.array([[3,0,1],[1,2,3]])]
        revised.append((block,3,tris,True))
    return revised

def experimental():
    fn=inspect.getsource(ex.read_exodus)
    key='    sizes = [len(group[2]) for group in groups]'
    assert fn.count(key)==1
    context=dict(vars(ex),subtile=subtile)
    exec(fn.replace(key,'    groups = subtile(groups)\n'+key),context)
    return context['read_exodus']

if __name__=='__main__':
    with TemporaryDirectory(dir='.') as dd:
        d=Path(dd).resolve()
        plain=check(d,0)
        original=box
        for i in range(4):
            tri=np.delete([5,6,7,8],i)
            def fixture_box(p,count):
                original(p,count)
                with netcdf_file(str(p),'a',mmap=False) as h:
                    h.variables['connect2'][:]=tri[None,:]
            with patch.object(ex,'read_exodus',experimental()),patch.dict(check.__globals__,box=fixture_box):
                print('shell',tri)
                new=check(d,1)
                xyz,ids,labels=read_surface_blocks(str(d/'box1.exo'))
                area=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)/2
                assert len(xyz)==12 and abs(area.sum()-.245)<1e-12
                assert abs(area[ids==labels.index('patch')].sum()-.03)<1e-12
                print('largest absolute level change, dB',abs(new-plain).max())
