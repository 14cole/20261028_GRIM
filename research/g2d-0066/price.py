"""Reprice real first meshes without solving. Never return a synthetic plan to the solver."""
from pathlib import Path
import sys,csv
from campaign import panel,transfer
sys.path.insert(0,'base')
import run
from ghost_backend.compressed import memory
from ghost_backend.execution.options import execution_scope,automatic_options
class EndOfQuote(Exception):pass
quote=memory.hmatrix_forecast
data=[]
def compare(n,d,count,batch,threads,resources,model,floor_gb=0.,storage_limit=None):
    rows=[]
    for paired in [True,False]:
        for width in [256,128]:
            f=quote(n,d,count,width,threads,dict(resources,hmatrix_pairing=paired),model,floor_gb,storage_limit)
            p=f['phase_bytes']
            rows.append(dict(case=key,n=d,initial_batch=batch,columns=count,paired=paired,width=width,
                     peak_MiB=f['peak_bytes']/2**20,operator_MiB=model['operator_bytes']/2**20,
                     inverse_MiB=model['inverse_bytes']/2**20,largest=max(p,key=p.get),
                     **{name+'_MiB':v/2**20 for name,v in p.items()}))
    data.extend(rows)
    raise EndOfQuote
def stop(*a,**kw):
    raise RuntimeError('Refuse assembly in a dry run')
memory.hmatrix_forecast=compare
run.h._assemble=stop
for key in sys.argv[2:] or panel+transfer+['wideember_8.2_2','wideinsert_16_2.5']:
    if key=='cyl192':continue  # Tile backend at 768 unknowns. No H-matrix quote.
    scene,path,units,f,degree=run.specimen(key)
    opts=dict(automatic_options(5. if key.startswith('wide') else 2.),basis_order=degree,mesh_strategy='global',
              angle_batch_size=256,assembly_threads=1,blas_threads=1,factorization='compressed',rhs_compression='auto')
    with execution_scope(opts,limit_blas=True),run.compact_samples():
        try:
            run.solver.solve_monostatic_rcs_2d(scene,[f],list(range(361)),geometry_units=units,
              material_base_dir=path,strict_quality_gate=True,compute_condition_number=True)
        except EndOfQuote:pass
        else:raise RuntimeError('missing first quote for '+key)
w=csv.DictWriter(sys.stdout,list(data[0]),lineterminator='\n')
w.writeheader()
w.writerows(data)
