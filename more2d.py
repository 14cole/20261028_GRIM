from attack import *
def check(name):
    opts=dict(basis_order=1,mesh_strategy='global',factorization='compressed',assembly_threads=1,blas_threads=1,rhs_compression='off')
    with patch.dict(os.environ,GHOST_2D_MIRROR_LU='0',GHOST_HMATRIX_MIN_UNKNOWNS='1'),patch.object(tree,'LEAF',16),execution_scope(opts,limit_blas=True),cpu._STATE.override(cpu.CPUState(kernel_only=True)):
        tag='against_fem_'+name
        r=run(tag,geo(models[name],-160),mono)
        if r:
            print('used',[(m.get('compressed') or {}).get('operator') for m in r['metadata']['compressed_factors']])
            report(tag,name,'m')
if __name__=='__main__':
    for name in models:
        if name!='touch': check(name)
