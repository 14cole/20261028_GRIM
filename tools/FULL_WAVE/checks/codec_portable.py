"""Portable byte, rounding and corruption checks without NumPy.

Run directly with Python -I -S. Only ctypes and the standard library are
needed. An optional CPU profile name and lane count distinguish QEMU runs.
"""
import argparse
import ctypes as ct
from hashlib import sha256
import json
import math
from pathlib import Path
import platform
import random
import struct
from time import perf_counter,process_time

TOP = 8388607


def dll():
    root = Path(__file__).resolve().parents[1]
    name = 'wave.dll' if platform.system()=='Windows' else 'wave.so'
    lib = ct.CDLL(str(root/'fullwave'/'lib'/name))
    for f,typ in ((lib.fw_pack24,ct.c_double),(lib.fw_unpack24,ct.c_int)):
        f.argtypes = ct.c_int,ct.c_void_p,ct.c_void_p
        f.restype = typ
    return lib


def sample(n):
    # Include extreme finite float32 values, half-way rounding, groups
    # with no energy, large relative range and maximum at each position.
    rng = random.Random(2938)
    values = []
    for j in range((n+31)//32):
        if j==0:
            a = [0.]*32
        elif j==1:
            a = [TOP,-TOP,.5,-.5,1.5,-1.5,4194303.5,-4194303.5]*4
        elif j==2:
            a = [2.**-149,-2.**-149,0.,-0.]*8
        elif j==3:
            a = [(2.-2.**-23)*2.**127,-2.**127,2.**-149,-.25]*8
        else:
            a = [rng.uniform(-1,1)*2.**rng.randrange(-122,123) for _ in range(32)]
            a[j%32] = 2.**125
        values.extend(a)
    return (ct.c_float*n)(*values[:n])


def reference(values):
    stored,decoded = bytearray(),bytearray()
    for i in range(0,len(values),32):
        part = values[i:i+32]
        scale = max(abs(x) for x in part)
        stored.extend(struct.pack('<f',scale))
        for x in part:
            q = int(math.copysign(abs(x)*(TOP/scale)+.5,x)) if scale else 0
            stored.extend(q.to_bytes(3,'little',signed=True))
            decoded.extend(struct.pack('<f',q*(scale/TOP)))
        stored.extend(bytes(3*(32-len(part))))
    return bytes(stored),bytes(decoded)


def run(lib):
    digest = sha256()
    worst = 0.
    total = 0
    for n in [31,32,33,127,255,256,257,1_391,*range(1024,1056)]:
        values = sample(n)
        packed,decoded = reference(values)
        # Keep both leading and trailing guards. The encoded stream may
        # start at any byte and the decoded stream at any float position.
        pre = n%13+1
        post = 17
        a = ct.create_string_buffer(b'\x8f'*(len(packed)+pre+post))
        b = ct.create_string_buffer(b'\x9e'*(len(decoded)+4+post))
        p,q = ct.byref(a,pre),ct.byref(b,4)
        err = lib.fw_pack24(n,values,p)
        assert 0.<=err<=4.1e-7
        assert a.raw==b'\x8f'*pre+packed+b'\x8f'*post+b'\x00'
        assert lib.fw_unpack24(n,p,q)==0
        assert b.raw==b'\x9e'*4+decoded+b'\x9e'*post+b'\x00'
        digest.update(a.raw)
        digest.update(b.raw)
        total += n
        worst = max(worst,err)
    for i in (0,3,31,32,513,1023,1024,1054):
        saved = values[i]
        for invalid in (math.nan,math.inf,-math.inf):
            values[i] = invalid
            assert lib.fw_pack24(n,values,p)<0.
        values[i] = saved
        j = pre+100*(i//32)
        a[j:j+4] = struct.pack('<f',-1.)
        assert lib.fw_unpack24(n,p,q)!=0
        a[j:j+4] = struct.pack('<f',math.nan)
        assert lib.fw_unpack24(n,p,q)!=0
        a[j:j+4] = struct.pack('<f',1.)
        k = j+4+3*(i%32)
        a[k:k+3] = b'\x00\x00\x80'
        assert lib.fw_unpack24(n,p,q)!=0
        assert lib.fw_pack24(n,values,p)>=0.
    return dict(samples=total,checksum=digest.hexdigest(),worst=worst)


def main():
    p = argparse.ArgumentParser()
    p.add_argument('cpu_model',nargs='?',default='native')
    p.add_argument('--expect',type=int)
    args = p.parse_args()
    start,cpu = perf_counter(),process_time()
    lib = dll()
    lanes = lib.fw_lanes()
    if args.expect:
        assert lanes==args.expect
    result = run(lib)
    data = dict(model=args.cpu_model,lanes=lanes,threads=1,system=platform.system(),
                wall_s=perf_counter()-start,worker_s=process_time()-cpu,**result)
    if platform.system()=='Linux':
        import resource
        names = (x for x in Path('/proc/cpuinfo').read_text().splitlines() if x.startswith('model name'))
        data.update(cpu=next(names).split(':',1)[1].strip(),
                    peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    print(json.dumps(data))


if __name__=='__main__':
    main()
