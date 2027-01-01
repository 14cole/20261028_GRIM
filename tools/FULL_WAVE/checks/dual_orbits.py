"""Project transmission responses on exact symmetries of the input sphere."""
from argparse import ArgumentParser
from functools import partial
from time import perf_counter, process_time
from unittest.mock import patch

import numpy as np
from scipy.spatial import cKDTree

from fullwave import loop_tree as lt, transmission_loops as tl, solve
from fullwave.direct import contract, factor_and_solve
from fullwave.files import frame
from fullwave.topology import norm

from .cycle_sweeps import group, GROUPS
from .dual_series import setup, R, CENTER, compare, pack, report
from .krylov_report import ROOT, read, field
from .radial_precision import cartesian


TRIALS = [
    ('weak',.02,180), ('weak',2.e-8,180), ('matched',2.e-8,180),
    ('magnetic',2.e-8,180), ('strong',2.e-8,180), ('solid',2.e-8,180),
    ('shell',2.e-8,180), ('double',2.e-8,180), ('double',2.e-8,650),
    ('shell',.2,500), ('weak',.02,500),
]


def verify(triangles):
    """All surfaces here come from one labeled input icosphere."""
    t = triangles-CENTER
    nodes,ids = np.unique(t.reshape(-1,3),axis=0,return_inverse=True)
    tree = cKDTree(nodes)
    faces = np.sort(ids.reshape(-1,3),axis=1)
    codes = lambda a: np.sort(np.ravel_multi_index(a.T,(len(nodes),)*3))
    base = codes(faces)
    for u in group():
        d,index = tree.query(nodes@u)
        assert d.max()<1.e-13 and len(np.unique(index))==len(nodes)
        np.testing.assert_array_equal(base,codes(np.sort(index[faces],axis=1)))


def pilot(data,p,r,pol,transmitter,options,stats,probes,cancel,*,capture=None,subtract=None):
    assert probes is None and transmitter is not None and not options.power_check
    source,basis = transmitter
    t = p.mesh.triangles
    center = .5*(p.mesh.points.min(0)+p.mesh.points.max(0))
    h = float(np.sqrt(norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).mean()))
    delta = p.k*h
    j,m = tl.bases(p.operator,p.electric,p.magnetic,None)
    a,b = tl.integrated(p.operator,h,1,None)
    z = tl.transform(a,b,j,m,delta,None)
    del a,b
    def waves(d,e):
        def project(left,v):
            return lt.projection(p.mesh,left.exterior,p.k,d,v,left.loops,left.tree,h,None)
        return np.vstack([project(j,e),-project(m,np.cross(e,d[:,None]))])
    q = list(group())
    rhs = np.hstack([waves(source@u,basis@u) for u in q])
    x = factor_and_solve(z,rhs,stats,None,'double')
    del z,rhs
    data['solve_s'] += perf_counter()-data['start']
    total = 0.
    begin,cpu = perf_counter(),process_time()
    for i,u in enumerate(q,1):
        distance = ((r+source)-(r+source)@u)@center
        phase = np.exp(1j*p.k*distance)
        a = contract(waves(r@u,pol@u),x[:,2*i-2:2*i],False)
        total = total+(-1j*p.k*delta/(4*np.pi))*a*phase[:,None,None]
        if i in GROUPS:
            old,t0,c0 = data.get(i,(0.,0.,0.))
            data[i] = (old+(-1. if capture is not None else 1.)*total/i,
                       t0+perf_counter()-begin,c0+process_time()-cpu)
    data['start'] = perf_counter()
    return total/len(q)


def reference(name,x):
    row, = [r for r in read(ROOT/'radial_precision.jsonl') if (r['kind'],r['ka'])==(name,x)]
    return cartesian(field(row,'coefficients'),x)


def run(index):
    kind,ka,minimum = TRIALS[index]
    args = setup(kind,ka,minimum)
    args['options'].update(power_check=None,interior_points=0,algorithm='loop_tree')
    verify(args['mesh'])
    truth = reference(kind,ka)
    data = dict(solve_s=0.)
    with patch.object(tl,'solve',partial(pilot,data)):
        data['start'] = start = perf_counter()
        tick = process_time()
        out = solve(**args)
        wall,ticks = perf_counter()-start,process_time()-tick
    d = out.diagnostics[0]
    a,e = args['azimuths'],args['elevations']
    r,_ = frame(np.repeat(a,len(e)),np.tile(e,len(a)))
    tx,_ = frame(*args['transmitter'])
    distance = (r+tx)@np.asarray(d.get('working_origin_m',np.zeros(3)))
    records = []
    for i in GROUPS:
        raw,elapsed,used = data[i]
        f = raw[:,[0,1,0,1],[0,1,1,0]]*np.exp(1j*(ka/R)*distance[:,None])
        if i==GROUPS[-1]:
            assert abs(f-out.field.reshape(-1,4)).max()<2.e-11*abs(truth).max()
        score = compare(f,truth,False)
        score.pop('misses')
        records.append(dict(order=i,score=score,values=pack(f),test_s=elapsed,test_cpu_s=used))
    report('dual_orbits',start,kind=kind,ka=ka,index=index,minimum=minimum,wall=wall,cpu_s=ticks,
           solve_s=data['solve_s'],detail=d,records=records)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,choices=range(len(TRIALS)))
    run(**vars(p.parse_args()))
