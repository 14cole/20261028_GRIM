"""Mixed batch microbenchmark restricted to the adaptive panel-pair kernel."""
import json
import sys
import time
import numpy as np
from trial import HERE, thin_gap, install
from blocks import make_z

mode = sys.argv[1]
install(mode)
obs, src = [], []
near = 0
for i in range(128):
    # Axis-aligned inner edge. Alternating geometries give v1 64 accurate frames.
    L = 1e-3 * (1+.002*i)
    off = .0001*(i%3)
    y = np.array([[0.,off],[L,off]])
    if i%2:
        x = np.array([[1.12*L,off+1e-11*L],[1.74*L,off+2e-11*L]])
        near += 1
    else:
        x = np.array([[1.12*L,off+.01*L],[1.74*L,off+.07*L]])
    z = make_z(x,y,81.,True)
    for bank, prefix in ((obs,'o'),(src,'s')):
        bank.append([z[prefix+n][0] for n in ('p0','p1','n')])
o=tuple(np.stack(v) for v in zip(*obs));s=tuple(np.stack(v) for v in zip(*src))
times=[]
for i in range(9):
    start=time.perf_counter(); result=thin_gap.thin_gap_moments(o,s,81.,True,True,True,degree=3)
    times.append(time.perf_counter()-start)
res=HERE/'results'
np.savez_compressed(res/(mode+'-batch.npz'),moments=result,obs=o,src=s)
(res/(mode+'-batch.json')).write_text(json.dumps(dict(seconds=times,near_pairs=near,ordinary_pairs=128-near),indent=2)+'\n')
