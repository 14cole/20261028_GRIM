"""Measure the packing and decoding cost separately from disk and BLAS."""
from argparse import ArgumentParser
from hashlib import sha256
from statistics import median
from time import perf_counter,process_time
import numpy as np

from fullwave.native import library
from .metrics import report


def data(n):
    rng = np.random.default_rng(9923)
    groups = (n+31)//32
    exponent = np.arange(groups,dtype=int)%25-20
    x = rng.standard_normal(size=(groups,32),dtype=np.float32)
    x *= np.exp2(exponent)[:,None]
    x[::46] = 0.
    x[::95] = x[::95,:1]
    return x.ravel()[:n]


def verify(x):
    """Independent rounded array, including half steps away from zero."""
    n = len(x)
    padded = np.zeros((n+31)//32*32,float)
    padded[:n] = x
    a = padded.reshape(-1,32)
    peak = np.maximum(np.max(abs(a),axis=1),np.finfo(np.float32).smallest_subnormal)
    a *= (8388607./peak)[:,None]
    a[:] = np.trunc(a+np.copysign(.5,a))*(peak/8388607.)[:,None]
    return padded[:n].astype(np.float32)


def timed(fn,args,reps):
    result = []
    for _ in range(reps):
        start,cpu = perf_counter(),process_time()
        rc = fn(*args)
        result.append([perf_counter()-start,process_time()-cpu])
    return rc,dict(wall_s=median(a for a,b in result),cpu_s=median(b for a,b in result),
                   trials=result)


def case(mode,n,reps):
    start = perf_counter()
    lib = library()
    x = data(n)
    packed = np.empty(((len(x)+31)//32,100),np.uint8)
    y = np.empty_like(x)
    encode,decode = lib.fw_pack24,lib.fw_unpack24
    args = n,x.ctypes.data,packed.ctypes.data
    back = n,packed.ctypes.data,y.ctypes.data
    assert encode(*args)>=0. and decode(*back)==0
    error,put = timed(encode,args,reps)
    rc,get = timed(decode,back,reps)
    assert rc==0 and 0<=error<4.1e-7
    for lo in range(0,n,1<<18):
        sl = slice(lo,lo+(1<<18))
        np.testing.assert_array_equal(y[sl],verify(x[sl]))
    diff = np.linalg.norm(x-y)/np.linalg.norm(x)
    np.testing.assert_allclose(error,diff,rtol=2.e-4)
    report('codec',start,mode=mode,lanes=lib.fw_lanes(),floats=n,bytes=x.nbytes,
           packed=packed.nbytes,repetitions=reps,pack=put,unpack=get,error=error,delta=float(diff),
           stored=sha256(packed).hexdigest(),restored=sha256(y).hexdigest())


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('mode',help='record the implementation used in this process')
    p.add_argument('--floats',type=int,default=1<<20)
    p.add_argument('--reps',type=int,default=9)
    args = p.parse_args()
    if args.floats<128 or args.floats>1<<26 or args.reps<=0:
        p.error('Choose a valid size and repetition count')
    case(args.mode,args.floats,args.reps)
