"""Separate retained and operator residual decomposition on seed 20261017. No method switch."""
from pathlib import Path
import sys,os,tempfile,subprocess,json
import numpy as np
from fits import one,other,ROOT,emit,audit
from results import read,match
CASE=os.environ.get('SPLIT_CASE','contrast')
if CASE not in ('insert','backed','contrast','contrast40'):raise ValueError(CASE)
EXTRA=CASE.startswith('contrast')
MODES=('standard','tail','weighted','fit')+(('both',) if EXTRA else ())
DEST='split.gz' if CASE=='contrast' else 'split-'+CASE+'.gz'

def solve(mode,folder):
    dense=(mode=='ref')
    sys.path.insert(0,str(ROOT/'base'))
    if mode in ('weighted','both'):os.environ['GHOST_HMATRIX_EXPERIMENT']='weighted'
    from ghost_backend.compressed import hmatrix
    if mode in ('both','fit'):hmatrix.fit_tolerance=lambda oracle:1e-13
    if mode=='tail':hmatrix._truncation_fraction=lambda targets:.05
    def hook(sweep,style,arm,tmp,batches,opts):
        orig=sweep.solve
        if dense:opts.update(factorization='dense',rhs_compression='off',dense_residual_storage='memory',ram_budget_gib=4.)
        def capture(factor,rhs,*args,**kwargs):
            idx=len(batches)
            x=orig(factor,rhs,*args,**kwargs)
            r=dict(b=audit.digest(rhs),x=audit.digest(x),shape=list(rhs.shape))
            if dense:
                for tag in MODES:
                    y=np.load(tmp/f'{tag}_x{idx}.npy',allow_pickle=False)
                    hy=np.load(tmp/f'{tag}_h{idx}.npy',allow_pickle=False)
                    ay=factor.a@y
                    stats={}
                    for part,v in [('retained',rhs-hy),('operator',hy-ay),('total',rhs-ay)]:
                        p,e=factor.backward_errors_by_column(y,rhs,v)
                        stats[part]=dict(physical=float(p.max()),eq=float(e.max()),e_over=int(sum(e>1e-12)))
                    r[tag]=stats
            else:
                np.save(tmp/f'{mode}_x{idx}.npy',x,allow_pickle=False)
                np.save(tmp/f'{mode}_h{idx}.npy',factor.a.matmul(x),allow_pickle=False)
            batches.append(r)
            return x
        sweep.solve=capture
    audit.attach=hook
    return one.perform(ROOT/'base',CASE,mode,'capture',0,folder)

def run():
    prior={}
    for name in (('extra','fits') if EXTRA else ('fits',)):
        for r in read(name+'-'+CASE+'.gz'):
            prior[r['tag']]=r['sample']
    with tempfile.TemporaryDirectory() as name, open(DEST,'xb') as f:
        for tag in MODES+('ref',):
            ans=json.loads(subprocess.check_output([sys.executable,'-B',__file__,tag,name],text=True))
            control=prior[tag if tag=='ref' else tag+'0']
            assert match(control,ans,'mesh scene fields quality n rhs condition factors')
            assert len(ans['batches'])==len(control['batches'])
            assert all(match(x,y,'b x shape') for x,y in zip(ans['batches'],control['batches']))
            emit(f,dict(tag=tag,sample=ans))
            print(tag,'reproduced',flush=True)
if __name__=='__main__':
    if len(sys.argv)>1:print(json.dumps(solve(sys.argv[1],Path(sys.argv[2])),allow_nan=False))
    else:run()
