"""Replay the chord geometry in the unmodified production API."""
import json,sys
import numpy as np
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified as certified
from cases import CASES,LOOKS_DEG,RADIUS_M
from reference import exact
from measure import errors


def drawing(n,case,units='meters',count=0):
    _,ratio,eps,mu = CASES[case]
    segments = []
    theta = (1-2*np.arange(n+1))*np.pi/n
    points = np.column_stack((np.cos(theta),np.sin(theta)))
    points[-1] = points[0]
    for typ,s in [(3,1.),(4,ratio)]:
        p = points*RADIUS_M*s/(.0254 if units=='inches' else 1.)
        pairs = [dict(x1=x,y1=y,x2=X,y2=Y) for (x,y),(X,Y) in zip(p,p[1:])]
        segments.append(dict(name='surface'+str(typ),properties=[str(typ),str(count),'0','1','0'],
                             seg_type=typ,point_pairs=pairs))
    mat = ['1',str(eps.real),str(eps.imag),str(mu.real),str(mu.imag)]
    return dict(segments=segments,ibcs=[],dielectrics=[mat])


def run(case,n,units='meters',count=0):
    f = CASES[case][0]*299792458/(2*np.pi*RADIUS_M)*1e-9
    record = dict(case=case,n=n,units=units,count=count,ghz=f)
    try:
        result=certified(drawing(n,case,units,count),[f],LOOKS_DEG.tolist(),geometry_units=units,
                         execution_options=dict(assembly_threads=1,blas_threads=1))
    except (ValueError,RuntimeError) as exc:
        return dict(record,refused=str(exc))
    assert result['metadata']['mesh_convergence_certified']
    for pol in ('HH','VV'):
        rows=result['co_solved_samples'][pol]
        assert np.allclose([r['theta_inc_deg'] for r in rows],LOOKS_DEG)
        v=np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in rows])
        record[pol]=dict(B=np.stack((v.real,v.imag),axis=1).tolist(),
                         **errors(v,exact(*CASES[case],pol)))
    return record


if __name__=='__main__':
    series = [('dip',16),('dip',32),('dip',64),('dip',128),('dip',16,'inches',10),
              ('magnetic',16),('film',16),('air',16)]
    for params in series:
        if len(sys.argv)>1 and params[:2]!=('dip',16):
            continue
        print(json.dumps(run(*params)),flush=True)
        if len(sys.argv)>1:
            break
