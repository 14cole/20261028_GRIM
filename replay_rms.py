"""Isolated list replay, cross-validated on every row. No solver defaults changed."""
from probe import *
import csv
from shapes import geometry
import localfix
class Done(BaseException):pass

def read(oracle,targets):
    op=targets[0]
    tree=op.tree
    k=140
    a,b=map(int,(tree.start[k],tree.stop[k]))
    leaves=np.flatnonzero(tree.left<0)
    mid=(tree.start[leaves]+tree.stop[leaves])//2
    ids=mid[(mid>=a)&(mid<b)]
    assert b-a==356 and len(leaves)==128
    rng=h._ranges(tree,tree.partition(op.eta)[0][k])
    cols=h._range_ids(rng)
    assert len(cols)==1069
    fetch=h._Fetcher(oracle,op.order,op.checkpoint,tail_rows=ids)
    val=fetch(ids,np.arange(op.n))
    for i,t in enumerate(targets):
        d=np.load(src/(t.oracle.pol+'-private.npz'),allow_pickle=False)
        assert np.array_equal(d['order'],op.order[a:b])
        assert np.max(abs(val[i][:,cols]-d['ref'][ids-a]))<1e-13
        rs=t.compression_rows[ids]
        DEN.append(rs*(abs(val[i]).sum(axis=1)+fetch.tails[i]))
        CS.append(t.compression_columns[cols])
    IDX.extend((ids-a).tolist())
    print('midpoints',IDX)
    raise Done

def measure(matrix,factors):
    score=0.
    hot=np.zeros(1069)
    worst=[]
    over=0
    for i,(x,pair) in enumerate(zip(matrix,factors)):
        l,r=pair
        e=abs(x-l@r).T
        env=e[IDX]
        norm=details[i]['norm']
        glob=env.sum(axis=1).max()/norm
        rel=((env/CS[i]).sum(axis=1)/DEN[i]).max()
        true=e.sum(axis=1)/norm
        score=max(score,np.linalg.norm(env,axis=1).max()*np.sqrt(env.shape[1])/norm)
        np.maximum(hot,env.max(axis=0)/norm,out=hot)
        over+=int(sum(true>1.e-11))
        worst.append((glob,rel,true.max()))
    return hot,np.array(worst),over,score

def check(guess,seed):
    m,n=1069,356
    rng=np.random.default_rng((seed,140))
    q=0
    def rows(ii):
        nonlocal q
        q+=len(ii)*n
        return [a[ii]for a in M]
    def get(ii,jj):
        nonlocal q
        q+=len(ii)*len(jj)
        return [a[np.ix_(ii,jj)]for a in M]
    def fit(ii):
        return h.cross_approximation(rows,None,(m,n),tol,guess,rng,submatrix=get,
                                     initial_rows=ii,svd_fraction=.05)[0]
    base=h._spread(h._initial_count(m,guess),m)
    heat,x,old,score=measure(M,fit(base))
    cost=q
    y,new=x,old
    accept=False
    if max(x[:,0])>2e-12 or score>1.5e-12:
        more=localfix.enrich(base,heat)
        if len(more)>len(base):
            _,z,obs,_=measure(M,fit(more))
            if (np.all(z[:,1]<=np.maximum(x[:,1],2.e-12)) and np.all(z[:,0]<=np.maximum(x[:,0],1.e-12))
                    and max(z[:,0])<.5*max(x[:,0])):
                accept=True
                y,new=z,obs
    return [seed,guess,cost,q-cost,int(accept),max(x[:,0]),max(x[:,2]),old,max(y[:,0]),max(y[:,2]),new,score]
if __name__=='__main__':
    src=Path(sys.argv[1])
    details=json.loads((src/'results.json').read_bytes())['details']
    M,IDX,DEN,CS,tol=[],[],[],[],[]
    for row in details:
        with np.load(src/(row['pol']+'-private.npz'),allow_pickle=False) as d:
            assert sha(d['ref'])==row['exact']
            M.append(np.ascontiguousarray((d['ref']*d['scale']).T))
            tol.append(row['cut']/.05)
    h._assemble=read
    s,path,units=geometry(ROOT/'main/tools/GHOST','foil')
    opts=dict(automatic_options(12.),mesh_strategy='global',basis_order=1,angle_batch_size=256,
         factorization='compressed',assembly_threads=1,blas_threads=1)
    try:
        with execution_scope(opts,limit_blas=True),compact_samples():
            solver.solve_monostatic_rcs_2d(s,[8.],list(range(361)),geometry_units=units,material_base_dir=path,
                                           strict_quality_gate=True,compute_condition_number=True)
    except Done:pass
    else:raise AssertionError
    with open('raw/sweep_rms.csv','x')as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow('seed guess entries extra accepted base_probe base_true base_misses final_probe final_true final_misses rms'.split())
        for seed in range(20261017,20261035):
            for guess in range(8,105):
                row=check(guess,seed)
                w.writerow(row)
                if row[3] or row[7]:print(*row,flush=True)
            f.flush()
