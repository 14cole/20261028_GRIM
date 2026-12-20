"""Inspect GHOST's actual automatically selected backend and reservation for two pool sizes."""
from material import setup,fs,automatic_options,execution_scope,compact_samples
from ghost_backend.twod.preparation import preparation_scope,sweep_mesh_scope
import sys,json
import numpy as np
def plans(name,freq,budget):
    s,d,u=setup(name)
    args=dict(geometry_snapshot=s,material_base_dir=d,geometry_units=u,frequencies_ghz=freq,
              elevations_deg=list(range(361)),strict_quality_gate=False,compute_condition_number=True)
    opts=dict(automatic_options(budget),mesh_strategy='global',assembly_threads=4,blas_threads=4,
              angle_batch_size=256,rhs_compression='auto',factorization='automatic')
    allplans=[]
    with execution_scope(opts,limit_blas=True),preparation_scope(),sweep_mesh_scope(freq),compact_samples():
        for width in [4,3,2]:
            room=budget-width*fs.WORKER_GIB
            raw=fs._plan(args,opts,False,freq,width,room,4)
            allplans.append([width,room,raw])
    return allplans
if __name__=='__main__':
    for width,room,raw in plans(sys.argv[1],list(map(float,sys.argv[2].split(','))),float(sys.argv[3])):
        print(width,round(room,2),[(r['frequency'],r['selection']['selected'][0],round(r['memory_gib'],2),round(r['cost'],1),r['temporary_disk_bytes'],r['angle_batch_size']) for r in raw],flush=True)
