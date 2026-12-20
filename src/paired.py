"""Check the audited paired-assembly case independently of single HH assembly."""
from pathlib import Path
import sys
import correct
from native_ref import scene,b,validate_options,linear_precision

def both(tag,compressed):
    assert compressed
    s,d,f,u=scene(tag)
    cfg=validate_options(dict(assembly_threads=1,blas_threads=1,basis_order=1,mesh_strategy='global',
        factorization='compressed',angle_batch_size=256,rhs_compression='auto',dense_residual_storage='auto'))
    with b.execution_scope(cfg,limit_blas=True),b.compact_samples(),linear_precision('double'):
        result=b.solve_monostatic_rcs_2d(s,[f],list(range(361)),geometry_units=u,material_base_dir=d,
                                          strict_quality_gate=False,compute_condition_number=True)
    result['samples']=result['samples'][1::2]
    return result

if __name__=='__main__':
    correct.execute=both
    correct.run(sys.argv[1],Path(sys.argv[2]),int(sys.argv[3]),int(sys.argv[4]))
