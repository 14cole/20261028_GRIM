"""Bitwise differential against pinned G2D-0074, including the AVX and scalar fallbacks."""
import ctypes as ct
from pathlib import Path
import sys
from types import SimpleNamespace
import numpy as np
sys.path.insert(0,'rc')
from ghost_backend.twod.assembly.native import far

libs = [Path(arm)/'ghost_backend/twod/assembly/native/libghost_far.so' for arm in ('stock','rc','wave')]
libs.append(Path('logs/scalar.so'))
def install(path):
    obj=ct.CDLL(str(path.resolve()))
    far._dll=lambda:obj
    for f in (far.library,far.tile_library,far.flux_library): f.cache_clear()
    assert far.library() and far.tile_library()

def binary(values):
    if values is None:return None
    return tuple(x.tobytes() if x is not None else None for x in values)

def exercise(path):
    install(path)
    rng=np.random.default_rng(475997)
    def complex_numbers(size):
        return rng.normal(size=size)+1j*rng.normal(size=size)
    for i in range(1024):
        q=(5,6,8,9,7,7,7,7)[i%8]
        m,n=rng.integers(1,8,2)
        extent=rng.choice([.003,.067,.4])
        x=rng.uniform(-extent,extent,(m,q,2))
        y=rng.uniform(-extent,extent,(n,q,2))
        y[:,:,0]+=rng.choice([.4,1.,1.1,2.,2.6,4.],size=(n,1))
        t=SimpleNamespace(native_checked=True,bounds=np.array([.001,1.,2.,3.,6.]),normalized_power=complex_numbers((4,13,2)))
        mask=rng.random((m,n))>.2
        if i%35==0:mask[:]=False
        if i%55==0:
            mask[-1,-1]=True
            x[-1,-1]=y[-1,-1]
        args=(t,2-.05j,x,y,rng.normal(size=q),rng.normal(size=(q,2)),
              rng.normal(size=(m,2)),rng.normal(size=(n,2)),mask,bool(i&8),True,True,bool(i&16))
        yield binary(far.far_block(*args,direct_flux=(i%41==0)))
    for i in range(512):
        m=int(rng.integers(1,32))
        n=int(rng.choice([1,15,16,17,32,73,211,511,512,513]))
        values=complex_numbers((2,m,n))
        weight=complex_numbers(64)
        r=rng.integers(64,size=m)
        c=rng.integers(64,size=(n,2))
        rows=rng.integers(-1,20,size=64)
        columns=rng.integers(-1,21,size=64)
        if i%4==0:
            rows[:]=-1
            r=np.arange(m)
            rows[:min(m,20)]=np.arange(min(m,20))
        if i%17==0:columns[:]=-1
        dest=complex_numbers((20,21)).copy(order='F' if i%2==0 else 'C')
        scale=rng.normal(size=(m,n) if i%3 else n)
        assert far.scatter_tile(dest,r,c,rows,columns,values,scale,weight)
        yield dest.tobytes()
ref=list(exercise(libs[0]))
for candidate in libs[1:]:
    for j,(a,b) in enumerate(zip(ref,exercise(candidate),strict=True)):
        assert a==b,(candidate,j)
    print(candidate, '1024 far calls and 512 mapped writes identical')
