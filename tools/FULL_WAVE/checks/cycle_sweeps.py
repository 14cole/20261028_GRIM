"""Pilot exact direction orbits for deep electrical dipole minima on a remeshed skin."""
from argparse import ArgumentParser
from functools import partial
from time import perf_counter,process_time
from unittest.mock import patch

import numpy as np

from fullwave import loop_tree as lt,solve
from fullwave.direct import factor_and_solve,contract
from fullwave.files import frame
from fullwave.screens import panel_loading
from fullwave.topology import norm
from .long_wave import job
from .loaded_loops import R,truth
from .metrics import report
from .prism_sweeps import pack
from .sheet_charges import LOADS,CASES
from .tensor_cases import compare


TRIALS = [3,5,6,7,8,9,10,13,14]
GROUPS = (1,3,12,24)


def group():
    for sign in (1,-1):
        for s in ((1,1,1),(1,-1,-1),(-1,1,-1),(-1,-1,1)):
            for j in range(3):
                yield sign*np.roll(np.diag(s),j,axis=1)


def pilot(data,p,r,pol,transmitter,options,stats,probes,cancel):
    assert probes is None and transmitter is not None and not options.power_check
    source,basis = transmitter
    t = p.mesh.triangles
    center = .5*(p.mesh.points.min(0)+p.mesh.points.max(0))
    h = float(np.sqrt(norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).mean()))
    delta = p.k*h
    sheet = p.operator.sheet
    loops,tree = lt.cycles(p.electric,sheet=sheet,scale=delta)
    v,s = lt.potentials(p.operator,h,1,None)
    z = lt.transform(v,s,loops,tree,delta,None)
    del v,s
    mass = panel_loading(p.mesh,sheet,p.electric,None,None)
    lt.add_sheet(z,mass,loops,tree,delta,None)
    def waves(d,e):
        return lt.projection(p.mesh,p.electric,p.k,d,e,loops,tree,h,None)
    q = list(group())
    b = np.hstack([waves(source@u,basis@u) for u in q])
    x = factor_and_solve(z,b,stats,None,'double')
    del z,b
    data['solve_s'] = perf_counter()-data['start']
    total = 0.
    begin,cpu = perf_counter(),process_time()
    for j,u in enumerate(q,1):
        # Apply the same orthogonal map to incident and receiving
        # polar vectors, then undo the center-of-rotation phase.
        distance = ((r+source)-(r+source)@u)@center
        phase = np.exp(1j*p.k*distance)
        a = contract(waves(r@u,pol@u),x[:,2*j-2:2*j],False)
        total = total+(-1j*p.k*delta/(4*np.pi))*a*phase[:,None,None]
        if j in GROUPS:
            data[j] = (total/j,perf_counter()-begin,process_time()-cpu)
    return total/len(q)


def run(index):
    name,ka,minimum = CASES[index]
    z = LOADS[name]
    y = truth(ka,z)
    args = job('pec',ka,minimum)
    args['blocks'] = {'*':dict(sheet=z)}
    args['options'].update(algorithm='loop_tree')
    if minimum==0:
        del args['options']['minimum']
    store = {}
    with patch.object(lt,'solve',partial(pilot,store)):
        store['start'] = start = perf_counter()
        cpu = process_time()
        out = solve(**args)
        wall,ticks = perf_counter()-start,process_time()-cpu
    d = out.diagnostics[0]
    a,e = args['azimuths'],args['elevations']
    r,_ = frame(np.repeat(a,len(e)),np.tile(e,len(a)))
    tx,_ = frame(*args['transmitter'])
    distance = (r+tx)@np.asarray(d.get('working_origin_m',np.zeros(3)))
    records = []
    for j in GROUPS:
        raw,elapsed,ucpu = store[j]
        f = raw[:,[0,1,0,1],[0,1,1,0]]*np.exp(1j*(ka/R)*distance[:,None])
        if j==GROUPS[-1]:
            assert abs(f-out.field.reshape(-1,4)).max()<1.e-12*abs(y).max()
        records.append(dict(order=j,score=compare(f,y,False),values=pack(f),test_s=elapsed,test_cpu_s=ucpu))
    report('axis_cycle',start,name=name,index=index,ka=ka,minimum=minimum,ohms=[z.real,z.imag],
           solve_s=store['solve_s'],wall=wall,cpu_s=ticks,detail=d,truth=pack(y),records=records)


if __name__=='__main__':
    parser = ArgumentParser()
    parser.add_argument('index',type=int,choices=range(len(CASES)))
    run(**vars(parser.parse_args()))
