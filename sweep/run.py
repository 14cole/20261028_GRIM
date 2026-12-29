from model import *
from pathlib import Path
import time,sys,tempfile,json
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
from ghost_backend.twod.samples import compact_samples,SampleTable,sample_column
from ghost_backend.io.solver_export import export_solver_result
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.execution.options import automatic_options
here=Path(__file__).resolve().parent
sizes={'small':(.01,24),'large':(.48,96)}
def drawing(name):
    r,n=sizes[name]
    a=np.linspace(0,-2*np.pi,n+1)
    v=np.c_[np.cos(a),np.sin(a)]*r/(1-np.pi**2/(3*n*n))
    v[-1]=v[0]
    return 'Title: PEC\nSegment: shell 2\nproperties: 2 0 0 0 0\n'+''.join('%.17g %.17g %.17g %.17g\n'%(*p,*q) for p,q in zip(v,v[1:]))+'IBCS_Resistances:\nDielectrics:\n'
def body(name,ids):
    snap=build_geometry_snapshot(*parse_geometry(drawing(name)))
    with compact_samples():
        ans=solve_monostatic_rcs_2d_certified(snap,F[ids].tolist(),A.tolist(),geometry_units='meters',
          execution_options=dict(automatic_options(),assembly_threads=1,blas_threads=1))
    assert ans['metadata']['mesh_convergence_certified']
    return ans
def extract(ans,ids):
    def col(table,key):
        got=sample_column(table,key)
        if got is None:got=np.array([row[key] for row in table])
        return got.reshape((len(ids),len(A)))
    fields=[]
    for pol in ['VV','HH']:
        table=ans['co_solved_samples'][pol]
        assert (col(table,'theta_inc_deg')==A).all()
        assert (col(table,'frequency_ghz')==F[ids,None]).all()
        fields.append(col(table,'rcs_amp_real')+1j*col(table,'rcs_amp_imag'))
    return np.stack(fields,axis=-1)
def write_trial(ans,v):
    # Keep original residuals of solved points only, mark whole export uncertified.
    ans['metadata']={'mesh_convergence_certified':False,'interpolated':True,'solved':ans['metadata'],
        'train_ghz':F[TRAIN].tolist(),'check_ghz':F[HOLD].tolist()}
    for j,p in enumerate(['VV','HH']):
        z=v[:,:,j].ravel()
        f=np.repeat(F,len(A))
        a=np.tile(A,len(F))
        lin=abs(z)**2/(4*(2e9*np.pi*f/C))
        ans['co_solved_samples'][p]=SampleTable(np.column_stack([f,a,a,lin,z.real,z.imag]),
            fields=('frequency_ghz','theta_inc_deg','theta_scat_deg','rcs_linear','rcs_amp_real','rcs_amp_imag'))
def chunk(arg):
    name,i=arg
    return body(name,[i])
def parallel(name,ids):
    import multiprocessing as mp
    from ghost_backend.twod.solver import _merge_frequency_results
    with mp.get_context('spawn').Pool(4) as pool,compact_samples():
        it=pool.imap(chunk,[(name,int(i)) for i in ids])
        def progress():
            for i,ans in enumerate(it):
                if (i+1)%25==0:print('done',i+1,'of',len(ids),flush=True)
                yield ans
        out=_merge_frequency_results(progress(),F[ids].tolist())
    return out
def run(name,kind):
    start=time.perf_counter()
    ids=np.arange(200) if kind=='full' else np.sort(np.r_[TRAIN,HOLD]) if kind=='trial' else np.array([0,100,199])
    ans=parallel(name,ids) if kind!='pilot' else body(name,ids)
    solved=time.perf_counter()
    check=None
    fallback=False
    if kind=='trial':
        y=extract(ans,ids)
        v=predict(y[np.searchsorted(ids,TRAIN)])
        check=score(v[HOLD],y[np.searchsorted(ids,HOLD)])
        if check[0]>.25 or check[1]>.002:
            fallback=True
            ans=parallel(name,np.arange(200))
        else:write_trial(ans,v)
    with tempfile.TemporaryDirectory(dir=here) as tmp:
        dest=Path(tmp)/'result.grim'
        export_solver_result(ans,str(dest),source_path='sweep.geo')
        saved=time.perf_counter()
        print(json.dumps(dict(name=name,kind=kind,solved=solved-start,total=saved-start,
            mib=dest.stat().st_size/(1<<20),checks=check,fallback=fallback)),flush=True)
        with np.load(dest,allow_pickle=False) as data:
            print('grid',data['rcs_complex'].shape,flush=True)
            np.save(here/f'{name}_{kind}.npy',data['rcs_complex'])
    if kind=='pilot':
        b=extract(ans,ids)
        x=waves(F[ids],sizes[name][0])
        print('relative to smooth cylinder, all angles',np.max(abs(b/x[:,None,:]-1),axis=(0,1)),flush=True)
if __name__=='__main__':run(*sys.argv[1:])
