"""Two unequal wings. Reuse the Round 6 mixed equations without changing application code."""
from pathlib import Path
import sys, inspect, time, resource
import numpy as np
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
SMALL=REPO/'PO_REVIEW_6/R5'
sys.path.insert(0,str(SMALL))
import mix

def main(n,f):
    src=inspect.getsource(mix.solve)
    def insert(a,b):
        nonlocal src
        assert src.count(a)==1
        src=src.replace(a,b)
    insert('    if audit is not None:audit.update',
           '    from wing_blocks import partition,controls_at_cut\n'
           '    blocks=partition(t,ed,geo._fins,N,root,L)\n'
           '    if audit is not None:audit.update')
    insert('if h in {8,16,24,32,48,64,M}:','if h==M:')
    insert('                shut=fixed+field(W[:-r],lu_solve(factor(L[:-r,:-r])[0],W[:-r]))',
           '                shut=fixed\n'
           '                controls.update(controls_at_cut(blocks,L,W,fixed,field,amp))')
    exec(src,vars(mix))
    start=time.process_time(),time.perf_counter()
    a=mix.solve('offset',n,f,control=True)
    with np.load(SMALL/f'band_offset_{n}_{f}_1_32_1_control.npz') as w:
        for k,v in [('connected',w['amp'][-1]),('root_zero',w['root_zero'])]:
            a[k+'_check_m']=np.abs(a[k]-v).max()
            print(k,a[k+'_check_m'],flush=True)
            np.testing.assert_allclose(a[k],v,atol=5.e-10,rtol=1.e-9)
    for k in ['blocked','root','root_xyz','amp']:del a[k]
    a.update(cpu_s=time.process_time()-start[0],wall_s=time.perf_counter()-start[1],
             peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    np.savez_compressed(HERE/f'wings_{n}_{f}.npz',**a)
if __name__=='__main__':main(*map(int,sys.argv[2:]))
