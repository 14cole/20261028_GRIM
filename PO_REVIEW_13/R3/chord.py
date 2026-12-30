"""Redistribute chord stations only and retain the Round 12 meridian elsewhere."""
from pathlib import Path
import sys
import numpy as np

HERE=Path(__file__).resolve().parent
R12=HERE.parents[1]/'PO_REVIEW_12'
sys.path.insert(0,str(R12/'R1'))
import stream
from stream import mesh

def model(n=40):
    assert n in (32,40)
    aft,lo=mesh.profile(32)
    front=mesh.profile(56)[0]
    line=np.vstack([aft[aft[:,1]<=.254],front[front[:,1]>.254]])
    assert len(line)==872
    assert line[lo,1]==.0508 and line[lo+32,1]==.2032
    ch,ix=mesh.profile(n)
    y=np.vstack([line[:lo+1],ch[ix+1:ix+n],line[lo+32:]])
    assert len(y)==872+n-32
    prior=mesh.profile
    try:
        mesh.profile=lambda *args,**kw:(y,lo)
        z=mesh.make(n,96,False,radial=16)
    finally:mesh.profile=prior
    s0=mesh.strip(line,96,10.125)[0]
    np.testing.assert_array_equal(z[0][:,:lo],s0[:,:lo])
    np.testing.assert_array_equal(z[0][:,lo+n:],s0[:,lo+32:])
    z[-1].update(root_count=n,span=16,target_n=56,compact=False,frozen=68+n-32)
    return z

def run(folder):
    z=model()
    meta=z[-1]
    h=2*meta['intervals']-1
    disk=16*(49*h*h+96*h*int(abs(z[3]).max()))
    print('Expected disk bytes',disk,flush=True)
    assert disk<10.5e9
    saved=stream.make
    try:
        stream.make=lambda *args,**kw:z
        out=stream.run(folder,40,16,56)
    finally:stream.make=saved
    assert out['disk_bytes']==disk
    np.savez_compressed(HERE/'chord40.npz',**out)

if __name__=='__main__':
    run(sys.argv[1])
