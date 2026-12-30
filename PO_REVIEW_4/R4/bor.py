"""Whole, bare and local finite differences using the unchanged GHOST code."""
from common import *
import resource,sys,time
sys.path.insert(0,str(ROOT/'tools/GHOST'))
from ghost_backend.bor.solver import solve_bor

def solve(case,f,fin,piece,ppw,equation):
    points=mesh(path(case,fin,piece),.299792458/(14*f),ppw//14)
    tick,start=time.process_time(),time.perf_counter()
    z=solve_bor(points,f*1e9,90.-EL,formulation=equation,mode_tol=1e-7,workers=1,
                **({'assembly':'streaming','stream_budget_gb':.5} if ppw>56 else {}))
    wall=time.perf_counter()-start
    cpu=time.process_time()-tick
    assert z['mode_converged'] and not z['warnings'],z['warnings']
    a=np.stack([z['amp_vv'],z['amp_hh']],axis=-1)
    assert np.isfinite(a).all()
    row=dict(case=case,GHz=f,band=int(fin),length_mm=piece,max_ppw=ppw,equation=equation,
             elements=len(points)-1,cpu_s=cpu,wall_s=wall,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
             **{k:z[k] for k in ('n_unknowns','modes_used','mode_cap','mode_last_relative_increment','max_cond','linear_residual')})
    print(case,f,fin,piece,ppw,equation,len(points)-1,round(cpu,2),round(wall,2),flush=True)
    return a[IDX],row

if __name__=='__main__':
    stats=[]
    for name in CASES:
        for f in FREQ:
            data={}
            for ppw in [14,28,56]:
                for piece in ([60] if ppw==14 else [60,20,36]):
                    for fin in ([True] if ppw==14 else [True,False]):
                        a,s=solve(name,f,fin,piece,ppw,'cfie')
                        data[f'c_{ppw}_{piece}_{int(fin)}']=a
                        stats.append(s)
                if ppw in [28,56]:
                    a,s=solve(name,f,True,60,ppw,'efie')
                    data[f'e_{ppw}_60_1']=a
                    stats.append(s)
            write('bor_cost.csv',stats)
            np.savez(HERE/f'bor_{name}_{f}.npz',looks=LOOKS,**data)
