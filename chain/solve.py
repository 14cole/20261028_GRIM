"""Run GHOST on a translated PEC cylinder and export the native grid."""
from exact import *
from pathlib import Path
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.execution.options import automatic_options

def drawing(name,n):
    angle=np.linspace(0,-2*np.pi,n+1)
    points=CENTER+R[name]*np.column_stack((np.cos(angle),np.sin(angle)))/(1-np.pi**2/(3*n*n))
    points[-1]=points[0]
    text='Title: translated PEC cylinder\nSegment: metal 2\nproperties: 2 0 0 0 0\n'
    text+=''.join('%.17g %.17g %.17g %.17g\n'%(*p,*q) for p,q in zip(points,points[1:]))
    return text+'IBCS_Resistances:\nDielectrics:\n'

def run(name,n,f):
    base=Path(f'{name}{n}')
    path=base.with_suffix('.geo')
    path.write_text(drawing(name,n))
    snap=build_geometry_snapshot(*parse_geometry(path.read_text()))
    opts=dict(automatic_options(),assembly_threads=1,blas_threads=1)
    print('Solving',name,n,f,flush=True)
    ans=solve_monostatic_rcs_2d_certified(snap,list(map(float,f)),AZ.tolist(),geometry_units='meters',
                                          execution_options=opts)
    meta=ans['metadata']
    print('Certified',meta.get('mesh_convergence_certified'),meta.get('polynomial_degree'),flush=True)
    assert meta['mesh_convergence_certified']
    B=np.full((len(AZ),len(f),2),complex(np.nan,np.nan))
    sigma=np.full(B.shape,np.nan)
    for p,pol in enumerate(POL):
        for row in ans['co_solved_samples'][pol]:
            i=AZ.tolist().index(row['theta_scat_deg'])
            j=list(f).index(row['frequency_ghz'])
            assert row['theta_inc_deg']==row['theta_scat_deg']
            B[i,j,p]=complex(row['rcs_amp_real'],row['rcs_amp_imag'])
            sigma[i,j,p]=row['rcs_linear']
    assert np.isfinite(B).all()
    np.savez_compressed(base.with_suffix('.npz'),B=B,sigma=sigma)
    print('Saved',export_solver_result(ans,str(base.with_suffix('.grim')),source_path=path.name),flush=True)

if __name__=='__main__':
    run('large',48,F)
    run('small',48,F)
    for name in ['large','small']:
        run(name,96,[10.])
