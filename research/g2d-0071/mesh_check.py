"""Stop at admission, before materializing any matrix."""
import sys
sys.path.insert(0,'challenge')
from run import solver,portfolio,G,automatic_options,execution_scope,compact_samples
class Done(BaseException):pass
def record(n,*args,**kw):
    if 'system_dofs' in kw:raise Done(n,kw['system_dofs'])
    raise AssertionError
solver._estimate_memory_gb=record
scene,path,u=portfolio.shapes.geometry(G,'foil')
print('GHz,graded,nodes,unknowns')
for f in range(1,11):
    for g in [False,True]:
        opts=dict(automatic_options(7.),basis_order=1,mesh_strategy='global',angle_batch_size=256,
                  assembly_threads=1,blas_threads=1,factorization='automatic',mesh_grading=g)
        with execution_scope(opts,limit_blas=True),compact_samples():
            try:
                solver.solve_monostatic_rcs_2d(scene,[f],list(range(361)),geometry_units=u,
                     material_base_dir=path,strict_quality_gate=True,compute_condition_number=True)
            except Done as e: print(f,int(g),*e.args,sep=',')
            else:raise AssertionError
