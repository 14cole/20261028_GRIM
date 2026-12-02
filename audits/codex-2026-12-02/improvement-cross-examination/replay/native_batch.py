"""Compile baseline and candidate, replay Claude's frozen call with counterbalanced order."""
import ctypes as ct
import hashlib
import json
import os
from pathlib import Path
import platform
import statistics as stats
import sys
import subprocess
import time
import numpy as np
sha = lambda data: hashlib.sha256(data).hexdigest()
snapshot = np.load('call_b1.npz')
d = lambda key, kind: np.ascontiguousarray(snapshot[key], dtype=kind)
obs, src, weights, phi, on, sn, mask = (d(v,t) for v,t in zip(['obs_pts','src_pts','weights','phi','obs_normals','src_normals','far'], [np.float64]*6+[np.uint8]))
k = complex(snapshot['k'])
bounds, coeff = d('bounds',np.float64), d('coeff',np.complex128)
mb,q,_ = obs.shape
nb=src.shape[0]
w=phi.shape[1]
p=ct.c_void_p
flags=list(map(int,snapshot['flags']))
arguments=[mb,nb,q,w,*(a.ctypes.data for a in (obs,src,weights,phi,on,sn,mask)),*flags,
           k.real,k.imag,len(bounds)-1,bounds.ctypes.data,coeff.shape[1]-1,coeff.ctypes.data]
names=['stock','batched','stock_avx2','batched_avx2']
funcs,builds={},{}
for name in names:
    src_name='far_'+name.split('_')[0]+'.c'
    cmd=['gcc','-O3','-std=c99','-ffp-contract=off','-shared','-fPIC']
    if name.endswith('_avx2'): cmd+=['-mavx2']
    cmd += [src_name,'-o',name+'.so','-lm']
    subprocess.run(cmd,check=True)
    builds[name]=dict(command=cmd,source_sha256=sha(Path(src_name).read_bytes()),binary_sha256=sha(Path(name+'.so').read_bytes()))
    f=ct.CDLL(str(Path(name+'.so').resolve())).ghost_far_block
    f.argtypes=[ct.c_int64,ct.c_int64,ct.c_int,ct.c_int]+[p]*7+[ct.c_int]*4+[ct.c_double]*2+[ct.c_int,p,ct.c_int,p]+[p]*3
    f.restype=ct.c_int
    funcs[name]=f

reuse = "--reuse-output" in sys.argv
fixed_outputs = [np.empty((w*w,mb,nb),dtype=np.complex128) for _ in range(3)] if reuse else None
def call(name):
    arrays=fixed_outputs if reuse else [np.empty((w*w,mb,nb),dtype=np.complex128) for _ in range(3)]
    # Commit writable pages outside the timed section for every library.
    for a in arrays:a.fill(0)
    ptrs=[a.ctypes.data for a in arrays]
    wall,cpu=time.perf_counter_ns(),time.thread_time_ns()
    status=funcs[name](*arguments,*ptrs)
    cpu,wall=time.thread_time_ns()-cpu,time.perf_counter_ns()-wall
    assert status==0
    return dict(library=name,wall_ms=wall/1e6,thread_cpu_ms=cpu/1e6,hashes=[sha(a.data) for a in arrays])

reference=call('stock')['hashes']
for name in names: assert call(name)['hashes']==reference
# Rotate initial ordering by block. Each forward + reverse block is paired.
runs=[]
for rep in range(12 if reuse else 8):
    rotation=rep%4
    order=names[rotation:]+names[:rotation]
    for name in order+list(reversed(order)):
        row=call(name)
        assert row['hashes']==reference
        row.pop('hashes')
        runs.append(dict(block=rep,**row))
def per_lib(name,key):
    a=[r[key] for r in runs if r['library']==name]
    return dict(median=stats.median(a),min=min(a),max=max(a),count=len(a))
summary={n:{k:per_lib(n,k) for k in ('wall_ms','thread_cpu_ms')} for n in names}
ratios={}
for a,b in [('batched','stock'),('batched_avx2','stock_avx2'),('stock_avx2','stock')]:
    values=[]
    for rep in range(12 if reuse else 8):
        tm=lambda n:stats.mean(r['wall_ms'] for r in runs if r['library']==n and r['block']==rep)
        values.append(tm(a)/tm(b))
    ratios[a+'_over_'+b]=dict(median=stats.median(values),block_ratios=values)
result=dict(affinity=sorted(os.sched_getaffinity(0)),compiler=subprocess.check_output(['gcc','--version'],text=True).splitlines()[0],
            cpu=[l.split(':',1)[-1].strip() for l in Path('/proc/cpuinfo').read_text().splitlines() if l.startswith('model name')][0],
            host=platform.platform(),captured_call_sha256=sha(Path('call_b1.npz').read_bytes()),table_degree=coeff.shape[1]-1,
            mask_shape=list(mask.shape),n_far=int(mask.sum()),quadrature=q,width=w,flags=flags,builds=builds,
            same_output_allocations_across_all_builds=reuse,hashes=reference,bit_identical_every_timed_call=True,summary=summary,runs=runs,ratios=ratios)
Path('native8_stable.json' if reuse else 'native8.json').write_text(json.dumps(result,indent=2))
print(json.dumps({'summary':summary,'ratios':ratios},indent=1))
