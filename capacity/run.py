"""Linux only. One certified solve per fresh process, saved arrays and OS high water mark."""
import os,resource,sys
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',GHOST_MAX_SOLVE_GB='3')
resource.setrlimit(resource.RLIMIT_AS,(3*1024**3,3*1024**3))
import json
from cases import *
from ghost_backend.bor import dispatch,streaming,solver,kernels


def peak():
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024


def main(mode,chords):
    ref=reference()
    if mode=='small':
        small_workspace()
    elif mode=='tiles':
        streaming.BOR_STREAM_TILE_BUDGET_GB=.064
    elif mode=='angle':
        solver.ANGULAR_CACHE_BUDGET_BYTES=16*MIB
    elif mode=='near':
        solver.NEAR_BATCH_KERNEL_BYTES=8_000_000
        kernels.NEAR_KERNEL_WORK_BYTES=8_000_000
    elif mode!='stock':
        raise ValueError(mode)
    options=dict(geometry_units='meters',workers=1,bor_options=dict(stream_spill='off'))
    geo=snapshot(chords=chords)
    preview=dispatch.estimate_bor_resources(geo,F,ANGLES.tolist(),**options)
    print('preview',preview['estimated_peak_gb'],preview['mesh_elements'],flush=True)
    start=peak()
    samples=[]
    def progress(done,total,message):
        samples.append((peak(),message))
    result=dispatch.solve_monostatic_rcs_bor_certified(geo,[F],ANGLES.tolist(),
             progress_callback=progress,**options)
    assert result['metadata']['mesh_convergence_certified']
    values=[]
    for pol in ('VV','HH'):
        rows=result['co_solved_samples'][pol]
        assert np.allclose(ANGLES,[r['theta_inc_deg'] for r in rows])
        values.append([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in rows])
    filename=f'{mode}-{chords}.npz'
    np.savez(filename,field=np.array(values),angles=ANGLES,frequency=F)
    with np.load(filename) as saved:
        arr=saved['field']
        assert np.array_equal(arr,values)
    row=dict(mode=mode,chords=chords,start_mib=start,peak_mib=peak(),
             forecast_gib=preview['estimated_peak_gb']*1e9/1024**3,
             held_gib=preview['held_assembly_gb']*1e9/1024**3,
             elements=preview['mesh_elements'],modes_cap=preview['mode_cap_estimate'],
             peak_field_pct=100*float(np.max(abs(arr/ref-1))),
             max_abs_dB=float(np.max(abs(20*np.log10(abs(arr/ref))))),
             stages=[s for i,s in enumerate(samples) if not i or s[0]>samples[i-1][0]])
    print(json.dumps(row),flush=True)
    assert row['peak_field_pct']<=2 and row['max_abs_dB']<=.25


if __name__=='__main__':
    main(sys.argv[1],int(sys.argv[2]) if len(sys.argv)>2 else 64)
