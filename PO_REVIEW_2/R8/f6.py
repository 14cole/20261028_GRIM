"""Repeat the original F6 grids at c7edff98, crossing the trial normals with F5."""
import csv
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import resource
import sys
import time
import numpy as np
from bounce import HERE, m, trial

MODES = ['original','turned','moved','random','quarter','fan','compound','diagonal']
METHODS = ['stock','stock_F5','patch','patch_F5']


def solve(job):
    archive, model, mode, method = job
    sys.path[:0] = [str(archive / p) for p in ('integrity','sweep')]
    import experiments as ex
    import per_frequency
    solver = trial() if method.startswith('patch') else m
    t, a, e, f = ex.get(model)
    tri, U, d, R = ex.variant(t,a,e,mode)
    pts, D, B, _, _ = ex.raw(tri,U,a,e,mode)
    start = time.process_time()
    body = solver.MeshBody(solver.MeshShape(pts))
    edges = body.edges_at(f)
    masked = method.endswith('F5')
    if masked:
        per_frequency.install(body)
    field = body.fields(D, f, workers=1, edges=edges)
    J = field[:,:,[0,2,2,1]].reshape(len(D),len(f),2,2)
    z = np.einsum('nai,nfab,nbj->nfij',B,J,B).reshape(len(D),len(f),4)[:,:,[0,3,1]]
    angles = z.reshape(len(a),len(e),len(f),3)
    assert np.isfinite(angles).all()
    forks = body._bounces.forks if masked else ''
    elapsed = time.process_time()-start
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    print(model,mode,method,len(tri),round(elapsed,3),forks,flush=True)
    return (model,mode,method,len(tri),elapsed,rss,forks), angles


def generate(archive):
    sys.path.insert(0, str(archive / 'integrity'))
    import experiments as ex
    jobs = [(archive, model, mode, method) for model in ['rocket','four']
            for mode in ['fan','compound','quarter','diagonal','original','turned','moved','random']
            for method in METHODS]
    fields = {}
    for model in ('rocket','four'):
        t, a, e, f = ex.get(model)
        for key, arr in zip(['az','el','GHz'],[a,e,f]):
            fields[f'{model}_{key}'] = np.asarray(arr)
    for i, n in enumerate([2,3]):
        fields['ref'+str(i)] = np.stack([np.load(archive/'integrity'/f'ref_four_{f}_{nn}.npy')
                                        for f,nn in [(1,n),(3,n+1)]],axis=2)
    with (HERE/'f6_cost.csv').open('w') as out, ProcessPoolExecutor(max_workers=4) as pool:
        w = csv.writer(out,lineterminator='\n')
        w.writerow('shape mode method triangles cpu_s worker_max_MiB forks'.split())
        for row, z in pool.map(solve, jobs):
            w.writerow(row)
            out.flush()
            fields['_'.join(row[:3])] = z
    np.savez_compressed(HERE/'f6.npz', **fields)


if __name__ == '__main__':
    generate(Path(sys.argv[1]).resolve())
