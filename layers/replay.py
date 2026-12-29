"""Explicit GHOST replay of selected provided impedance-table points."""
from map import *
from ghost_backend.geometry.io import parse_geometry,build_geometry_snapshot
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified as solve
geo=build_geometry_snapshot(*parse_geometry((F/'2d_outer_envelope.geo').read_text()))
for f in [1.,10.,17.8]:
    tab=np.loadtxt(F/'example_coating_30mil.csv',skiprows=1,delimiter=',')
    R,X=tab[tab[:,0]==f*1.e9][0,1:]
    result=solve(geo,[f],[0.,45.,90.],geometry_units='inches',material_base_dir=str(F),execution_options=dict(assembly_threads=1,blas_threads=1))
    for pol in ['VV','HH']:
        a=np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in result['co_solved_samples'][pol]])
        b=modes('ibc',f,51.562,.762,4-.1j,1,pol,z=R+1j*X)
        c=modes('backed',f,51.562,.762,4-.1j,1,pol)
        print(f,pol,result['metadata']['mesh_convergence_certified'],abs(a),'smooth IBC',abs(b),'smooth full',abs(c),'dB vs IBC',db(a/b),'dB vs solid',db(a/c),flush=True)
