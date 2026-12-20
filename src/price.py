from sweeps import setup,fs,automatic_options,execution_scope,np
from ghost_backend.twod.preparation import sweep_mesh_scope,preparation_scope
from ghost_backend.execution.options import cpu_allocation_scope
import sys
def prices(name,budget,freq,size=None):
    s,d,units=setup(name)
    if size:
        for seg in s['segments']:seg['properties'][1]=str(size)
    args=dict(geometry_snapshot=s,material_base_dir=d,geometry_units=units,frequencies_ghz=freq,elevations_deg=list(range(361)),strict_quality_gate=False,compute_condition_number=True)
    options=dict(automatic_options(budget),mesh_strategy='global',assembly_threads=4,blas_threads=4,factorization='automatic')
    print(name,budget,flush=True)
    with execution_scope(options),preparation_scope(),sweep_mesh_scope(freq),cpu_allocation_scope(4):
        for w in (4,3,2,1):
            b=budget-(.5*w if w>1 else 0.)
            jobs=fs._plan(args,options,False,freq,w,b,4)
            print(w,round(b,2),'fit' if len(jobs)>=w and sum(sorted(j['memory_gib'] for j in jobs)[:w])<=b else '-',[(j['selection']['selected'][0],round(j['memory_gib'],2),round(j['cost'],1),j['angle_batch_size']) for j in jobs],flush=True)
if __name__=='__main__':
    prices('trap2',3.3,[6,8,10,12,18,24,30,36])
    prices('blob3',3.25,[.8,1,1.2,1.4,2,2.8,3.5])
    prices('foil',3.3,[.28,.35,.5,.6,.8,1.0,1.2])
    prices('rotated80',3.4,[.7,1,1.25,1.45,1.65,2],85)
