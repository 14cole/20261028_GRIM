"""Direct smooth-profile GHOST controls for the 96 x 8 inch PEC calibration cylinder and ogive."""
import os,sys,time,resource
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
ROOT=Path(os.environ['GRIM_ROOT']).resolve()
sys.path.insert(0,str(ROOT/'tools/GHOST'))
from ghost_backend.bor import dispatch as solver
from ghost_backend.assembly.fields import bodies_from_bor_solver_result
assert Path(solver.__file__).resolve().is_relative_to(ROOT)

AZ=np.arange(0.,360.,5.)
EL=np.array([-60.,0.,60.])
C=.299792458
def profile(f,p):
    R,L=.1016,.6096
    rho=(R**2+L**2)/(2*R)
    theta=np.arcsin(L/rho)
    count=int(np.ceil(rho*theta*f*p/C))
    angles=np.linspace(0,theta,count+1)
    line=np.vstack([[[0.,0.],[R*2/3,0.],[R,.254]],
         np.column_stack((R-rho+rho*np.cos(angles),1.8288+rho*np.sin(angles)))])
    line[-1]=[0.,2.4384]
    return line
def solve(line,f,p,alpha=.5):
    t,w=time.process_time(),time.perf_counter()
    mid=1.2192
    q=line[::-1]-[0.,mid]
    pairs=[dict(x1=r,y1=z,x2=s,y2=h) for (r,z),(s,h) in zip(q[:-1].tolist(),q[1:].tolist())]
    geom=dict(title='96 inch PEC smooth control',segment_count=1,dielectrics=[],ibcs=[],
              segments=[dict(name='skin',seg_type=2,properties=[2,-p,0,0,0],point_pairs=pairs)])
    out=solver.solve_monostatic_rcs_bor(geom,[f],(90-EL[::-1]).tolist(),geometry_units='meters',
                  workers=1,cfie_alpha=alpha,stream_budget_gb=.15)
    a=bodies_from_bor_solver_result(out)[f]
    np.testing.assert_allclose(a['theta_deg'],90-EL[::-1])
    z=np.stack([a['amp_vv'],a['amp_hh']],axis=-1)[::-1]
    z*=np.exp(4j*np.pi*f/C*mid*np.sin(np.radians(EL)))[:,None]
    m=out['metadata']
    s=m['per_frequency'][0]
    data=dict(cpu_s=time.process_time()-t,wall_s=time.perf_counter()-w,
        peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        intervals=s['mesh_elements_total'],modes=s['modes_used'],unknowns=s['n_unknowns'],alpha=m['cfie_alpha'],
        converged=s['mode_converged'],residual=m['residual_norm_max'],cond=m['condition_est_max'],
        warning=str(m['warnings']),primitives=len(pairs),p=p)
    print(f,data,flush=True)
    data['amp']=np.tile(z[None,:,:],(len(AZ),1,1))
    return data

if __name__=='__main__':
    f,p=map(int,sys.argv[1:3])
    out=solve(profile(f,p),f,p)
    np.savez_compressed(HERE/f'smooth_{f}_{p}.npz',az=AZ,el=EL,GHz=f,**out)
