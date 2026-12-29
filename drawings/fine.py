"""Replay the largest law discrepancy with denser negative N and consistent monostatic calls."""
from cases import drawing
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_survey
from identities import relative
import numpy as np
angles=np.arange(0,360,15)
def response(i,density):
    _,s=drawing(i)
    snap=build_geometry_snapshot(*parse_geometry(s.replace(' -20 ',' -%d '%density)))
    out=solve_monostatic_rcs_2d_survey(snap,[1.],angles.tolist(),'meters',
            execution_options=dict(assembly_threads=1,blas_threads=1,mesh_strategy='global'))
    return np.array([[complex(v['rcs_amp_real'],v['rcs_amp_imag']) for v in out['co_solved_samples'][p]]
              for p in ('VV','HH')])
for density in (20,40,80):
    for pol,u,v in zip(('VV','HH'),response(0,density),response(6,density)):
        e=20*np.log10(abs(v/u))
        k=np.argmax(abs(e))
        print(density,pol,'max complex percent',100*relative(v,u),'largest level change dB',e[k],
              'angle',angles[k],'below bare peak',20*np.log10(max(abs(u))/abs(u[k])))
