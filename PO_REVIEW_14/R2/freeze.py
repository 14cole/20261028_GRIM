"""Keep the singular and near-pair decisions of T on both physical surfaces."""
from pathlib import Path
import ctypes as ct
import subprocess
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent

def capture():
    from cross import adapt,run,old_band,subdivide
    split=adapt('A','T')
    def audit(n,f,M,**kw):
        t,ed,_,N=old_band('full',n,1,False,False)
        z=t.copy()
        z[split.mask]=subdivide(split.sides,split.points[1])
        np.savez_compressed(HERE/'band.npz',T=t,F=z,mask=split.mask)
        raise SystemExit
    run.solve.fixed.compress.run=audit
    run.solve.run(6,16,'geometry')

def decisions(t,z):
    from scipy.spatial import cKDTree
    def shape(v):
        c=v.mean(1)
        return c,np.max(np.linalg.norm(v-c[:,None,:],axis=2),axis=1)
    a,b=shape(t)
    x,y=shape(z)
    # Every potentially near F pair lies inside this search ball on T.
    radius=5.2*max(b.max(),y.max())+2*np.linalg.norm(a-x,axis=1).max()
    i,j=cKDTree(a).query_pairs(radius+1.e-10,output_type='ndarray').T
    def distance(c,r):
        return np.linalg.norm(c[i]-c[j],axis=1)/(r[i]+r[j])
    u,v=distance(a,b),distance(x,y)
    rows=[]
    for cut in [1.15,2.6]:
        left=u<cut;right=v<cut
        rows.append([cut,left.sum(),right.sum(),(left^right).sum(),
                     min(abs(u-cut).min(),abs(v-cut).min())])
    return pd.DataFrame(rows,columns=['threshold','T_count','F_count','changed','min_margin'])

def install(ds,folder):
    # Only the two distance tests use the reference triangles. All
    # source/test integrals still use the actual F coordinates.
    folder=Path(folder).resolve()
    src=(folder/'orbit.cpp').read_text()
    for before,after in [
        ('int cnt){','int cnt,const V*ref){\n T* h=new T[nt];\n for(int l=0;l<nt;l++)h[l].init(ref+3*l);'),
        ('double ratio=mag(A.o-B.o)/(A.rad+B.rad);',
         'double ratio=mag(h[i].o-h[j].o)/(h[i].rad+h[j].rad);'),
        ('delete[]t;','delete[]t; delete[]h;')]:
        assert src.count(before)==1
        src=src.replace(before,after)
    cpp=folder/'fixed_rule.cpp'
    so=cpp.with_suffix('.so')
    cpp.write_text(src)
    subprocess.run(['g++','-O3','-march=native','-std=c++17','-fPIC','-shared',str(cpp),'-o',str(so)],check=True)
    alt=ct.CDLL(str(so)).orbit
    alt.argtypes=[*ds.orbit.argtypes,ct.c_void_p]
    alt.restype=None
    with np.load(HERE/'band.npz') as f:
        t,z=f['T'],f['F']
    def frozen(*args):
        assert args[1]==len(t) and t.flags.c_contiguous
        actual=np.ctypeslib.as_array(ct.cast(args[0],ct.POINTER(ct.c_double)),shape=z.shape)
        np.testing.assert_allclose(actual,z,rtol=0.,atol=1.e-14)
        alt(*args,t.ctypes.data)
    ds.orbit=frozen

if __name__=='__main__':capture()
