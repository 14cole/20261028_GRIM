"""G2D-0045 diagnostic. No fit is selected automatically. One lane per case."""
import json,sys,subprocess,tempfile,os,time
from pathlib import Path
import numpy as np
import audit,one
from run import emit,ROOT
from panel import errors
from cases import make
def other(root,key):
    if key not in ('shift','contrast','contrast40'):return make(root,key)
    snap,folder,units,f,cap,degree=make(root,'backed' if key=='shift' else 'insert')
    if key=='shift':
        for pt in snap['segments'][1]['point_pairs']:
            for i in ('1','2'):pt['x'+i]+=.005
        f=3.67
    else:
        snap['dielectrics'][2][1]='100' if key=='contrast' else '40'
        f=1.23
    return snap,folder,units,f,cap,degree
one.make=other

VARIANTS=['standard','weighted','tail','fit']
def worker(key,arm,rep,tmp):
    if arm in ('weighted','both'):os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted'
    sys.path.insert(0,str(ROOT/'base'))
    from ghost_backend.compressed import hmatrix as h
    original=h.HMatrixOperator.__init__
    def init(self,*a,**kw):
        if rep:kw['seed']=20261017+rep
        return original(self,*a,**kw)
    h.HMatrixOperator.__init__=init
    if arm=='tail':h._truncation_fraction=lambda targets:.05
    if arm in ('fit','both'):h.fit_tolerance=lambda oracle:1e-13
    def hook(sweep,mode,method,where,batches,opts):
        dense=method=='ref'
        if dense:opts.update(factorization='dense',rhs_compression='off',dense_residual_storage='memory',ram_budget_gib=4.)
        orig=sweep.solve
        def capture(factor,rhs,*a,**kw):
            x=orig(factor,rhs,*a,**kw)
            idx=len(batches)
            row=dict(b=audit.digest(rhs),x=audit.digest(x),shape=list(x.shape))
            if not dense:
                op=factor.a
                row.update(seed=op.seed,tol=op.tolerance,tail=op.svd_fraction,weighted=op.tree.weighted)
                np.save(where/f'{method}{rep}_{idx}.npy',x,allow_pickle=False)
            else:
                assert factor.a.dtype==np.complex128 and factor._condition_scaling is not None
                for path in sorted(where.glob(f'*_{idx}.npy')):
                    y=np.load(path,allow_pickle=False)
                    assert y.shape==x.shape and np.isfinite(y).all()
                    p,e=factor.backward_errors_by_column(y,rhs,rhs-factor.a@y)
                    assert np.isfinite(p).all() and np.isfinite(e).all()
                    row[path.stem.split('_')[0]]=dict(physical=float(p.max()),eq=float(e.max()),
                        p_over=int(sum(p>1e-12)),e_over=int(sum(e>1e-12)))
            batches.append(row)
            return x
        sweep.solve=capture
    audit.attach=hook
    return one.perform(ROOT/'base',key,arm,'audit',rep,tmp)

def run(key,folder,out):
    allrows={}
    variants=VARIANTS if key in ('insert','backed') else ['standard','tail']
    for rep in range(3):
        if os.environ.get('MORE'):variants=['weighted','fit','both']
        order=variants if (rep+(key=='insert' or key in ('ramp','loose','shift','contrast')))%2==0 else variants[::-1]
        for arm in order:
            t=time.perf_counter()
            proc=subprocess.run([sys.executable,'-B',__file__,key,arm,str(rep),str(folder)],capture_output=True,text=True)
            tag=arm+str(rep)
            if proc.returncode:
                print(key,tag,proc.stderr[-900:],flush=True)
                emit(out,dict(key=key,tag=tag,failed=proc.returncode,reason=proc.stderr.splitlines()[-1][:260]))
                continue
            r=json.loads(proc.stdout)
            r.update(cold=time.perf_counter()-t)
            (folder/(arm+'.npy')).rename(folder/(tag+'.npy'))
            allrows[tag]=r
            print(key,tag,round(r['seconds'],2),r['backend'],r['batches'][0]['seed'],flush=True)
            emit(out,dict(key=key,tag=tag,sample=r))
    cmd=[sys.executable,'-B',__file__,key,'ref','0',str(folder)]
    ref=json.loads(subprocess.check_output(cmd,text=True))
    truth=np.load(folder/'ref.npy',allow_pickle=False)
    fields={}
    for tag,r in allrows.items():
        assert r['mesh']==ref['mesh'] and r['scene']==ref['scene']
        assert [b['b'] for b in r['batches']]==[b['b'] for b in ref['batches']]
        fields[tag]=errors(np.load(folder/(tag+'.npy'),allow_pickle=False),truth)
        print(key,tag,fields[tag]['misses'],sum(b[tag]['e_over'] for b in ref['batches']),flush=True)
    emit(out,dict(key=key,tag='ref',sample=ref,fields=fields))

if __name__=='__main__':
    if len(sys.argv)>2:
        print(json.dumps(worker(sys.argv[1],sys.argv[2],int(sys.argv[3]),Path(sys.argv[4])),allow_nan=False))
    else:
        key=sys.argv[1]
        with tempfile.TemporaryDirectory() as folder,open(('extra-' if os.environ.get('MORE') else 'fits-')+key+'.gz','xb') as out:
            run(key,Path(folder),out)
