"""Read the geometry of the affected list. No solve."""
from probe import *
from ghost_backend.runs.inputs import load_geometry_snapshot
class End(BaseException):pass
def layout(oracle,targets):
    o=targets[0]
    tree=o.tree
    print('kind',type(o.oracle).__name__,'eta',o.eta)
    far,_=tree.partition(o.eta)
    rr=h._ranges(tree,far[140])
    idx=h._range_ids(rr)
    ids=o.order[idx]
    xy=o.coordinates[ids]
    dof=(o.oracle.layout or {}).get('dof_map',{})
    print(rr,dof,len(ids))
    print('ids',ids[175:203],ids[341:371])
    print('xy',xy[341:348])
    out=ROOT/'local'/'map.npz'
    np.savez(out,ids=ids,xy=xy,source=idx,order=o.order,rows=o.compression_rows[tree.start[140]:tree.stop[140]],col=o.compression_columns[idx])
    print('scale',np.unique(o.compression_rows),np.unique(o.compression_columns))
    raise End
if __name__=='__main__':
    h._assemble=layout
    opts=dict(automatic_options(12.),assembly_threads=1,blas_threads=1,basis_order=1,mesh_strategy='global',angle_batch_size=256)
    s,d=load_geometry_snapshot(str(ROOT/'main/tools/GHOST/ghost_backend/airfoil.geo'),{})
    try:
        with execution_scope(opts,limit_blas=True),compact_samples():
            solver.solve_monostatic_rcs_2d(s,[8.],list(range(361)),geometry_units='inches',material_base_dir=d,
                strict_quality_gate=True,compute_condition_number=True)
    except End:pass
