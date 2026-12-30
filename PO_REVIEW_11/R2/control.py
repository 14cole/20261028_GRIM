"""GHOST bare-body controls with the same profile and aft phase reference as Round 9."""
from pathlib import Path
import resource
import sys
import time
import numpy as np

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'PO_REVIEW_9/R3'))
import smooth
from ghost_backend.bor import dispatch as d
from ghost_backend.bor.solver import solve_bor

def nodes(line,f,p):
    q=line[::-1]-[0.,1.2192]
    pairs=[dict(x1=r,y1=z,x2=s,y2=h) for (r,z),(s,h) in zip(q[:-1].tolist(),q[1:].tolist())]
    geom=dict(title='96 inch PEC smooth control',segment_count=1,dielectrics=[],ibcs=[],
              segments=[dict(name='skin',seg_type=2,properties=[2,-p,0,0,0],point_pairs=pairs)])
    chains=d._chains_from_snapshot(geom,1.)
    assert d._classify(chains)=='conductor'
    groups,_,axis_tol=d._prepare_bor_groups(chains,'conductor')
    points,_,_=d._mesh_generatrix(groups[0],smooth.C/f,d.MAX_ELEMENTS_DEFAULT,axis_tol)
    return points

def diagnostic(line,f,p,tag):
    t,w=time.process_time(),time.perf_counter()
    points=nodes(line,f,p)
    increments=[]
    condition=[]
    def capture(mode,limit):
        # The pinned solver invokes progress immediately after each contribution.
        frame=sys._getframe(1)
        assert frame.f_code.co_name=='_mode_sweep_impl'
        state=frame.f_locals
        assert mode==len(increments)==state['w_am'] and state['signed_mode_symmetry']
        increments.append(state['dF'].copy())
        condition.append(state['cond'])
    v=solve_bor(points,f*1.e9,(90-smooth.EL[::-1]).tolist(),formulation=tag,workers=1,stream_budget_gb=.15,progress=capture)
    assert v['formulation']==tag and v['boundary_model']=='pec'
    np.testing.assert_array_equal(v['theta_deg'],90-smooth.EL[::-1])
    z=np.stack([v['amp_vv'],v['amp_hh']],axis=-1)[::-1]
    z*=np.exp(4j*np.pi*f/smooth.C*1.2192*np.sin(np.radians(smooth.EL)))[:,None]
    data=dict(cpu_s=time.process_time()-t,wall_s=time.perf_counter()-w,
        peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
        intervals=len(points)-1,modes=v['modes_used'],unknowns=v['n_unknowns'],
        alpha={'cfie':.5,'efie':1.,'mfie':0.}[tag],
        converged=v['mode_converged'],residual=v['linear_residual'],cond=v['max_cond'],
        warning=str(v['warnings']),primitives=len(line)-1,p=p,assembly=v['assembly'],precision=v['table_precision'])
    print(f,tag,data,flush=True)
    data['amp']=np.tile(z[None,:,:],(len(smooth.AZ),1,1))
    m=np.stack(increments).transpose(0,2,1)[:,::-1,:]
    m*=np.exp(4j*np.pi*f/smooth.C*1.2192*np.sin(np.radians(smooth.EL)))[None,:,None]
    np.testing.assert_allclose(z,m.sum(axis=0),rtol=1.e-11,atol=1.e-14)
    data['increments']=m
    data['condition_by_mode']=np.array(condition)
    data['points']=points
    return data

if __name__=='__main__':
    f=float(sys.argv[1])
    p=int(sys.argv[2])
    tag=sys.argv[3]
    line=smooth.profile(f,p)
    out=smooth.solve(line,f,p) if tag=='smooth' and p==8 else diagnostic(line,f,p,'cfie' if tag=='smooth' else tag)
    np.savez_compressed(HERE/f'{tag}_{f:g}_{p}.npz',az=smooth.AZ,el=smooth.EL,GHz=f,profile=line,**out)
