"""Price cylinder meshes. No operator assembly or solve in this script."""
import os,resource
os.sched_setaffinity(0,{min(os.sched_getaffinity(0))})
os.environ.update(OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',GHOST_MAX_SOLVE_GB='12')
resource.setrlimit(resource.RLIMIT_AS,(3*1024**3,3*1024**3))
from cases import *
import csv
from ghost_backend.bor.dispatch import estimate_bor_resources


def price(kind,diameter,backend):
    # At frequency C Hz the free-space wavelength is 1 m.
    preview=estimate_bor_resources(snapshot(kind,diameter/2),C*1e-9,ANGLES.tolist(),
            geometry_units='meters',workers=1,mesh_certification=True,
            bor_options=dict(stream_spill='off',factorization=backend))
    plan=preview['worker_plan']
    scale=1e9/1024**3
    peak=scale*preview['estimated_peak_gb']
    return dict(shape=kind,backend=backend,diameter=diameter,
        elements=preview['mesh_elements'],unknowns=preview['n_unknowns_estimate'],
        cap=preview['mode_cap_estimate'],held_GiB=scale*preview['held_assembly_gb'],
        near_GiB=scale*preview['near_junction_operator_gb'],
        linear_GiB=scale*plan['linear_peak_gb'],peak_GiB=peak,
        budget_GiB=scale*plan['memory_limit_gb'],within12=int(peak<=CAP_GIB))


if __name__=='__main__':
    import sys
    selected=sys.argv[1:] or ['pec','dielectric','coated']
    with open('forecasts.csv','a' if sys.argv[1:] else 'w') as out:
        writer=None
        for kind in selected:
            for mode in ('dense','compressed'):
                lo,hi=0.,None
                for step in range(22):
                    d=.5 if lo==0 else (2*lo if hi is None else .5*(lo+hi))
                    row=price(kind,d,mode)
                    if writer is None:
                        writer=csv.DictWriter(out,fieldnames=row.keys(),lineterminator='\n')
                        if not sys.argv[1:]: writer.writeheader()
                    writer.writerow(row)
                    out.flush()
                    if row['within12']:
                        lo=d
                    else:
                        hi=d
                    if (hi is not None and hi-lo<=(4 if mode=="compressed" else .25)) or lo>=128: break
                print(kind,mode,lo,hi,flush=True)
