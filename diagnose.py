"""Main-only attribution, never used in the timed pairs. No change in thresholds."""
import sys,os,json,tempfile,subprocess
from pathlib import Path
import numpy as np
import audit,one
from run import ROOT,emit
from panel import errors

MODES=('hier_auto','hier_direct','dense_auto','dense_direct')
def hook(sweep,mode,arm,tmp,batches,opts):
    automatic=mode.endswith('_auto')
    dense=mode.startswith('dense')
    reference=mode=='dense_direct'
    opts.update(rhs_compression='auto' if automatic else 'off')
    if dense:opts.update(factorization='dense',dense_residual_storage='memory',ram_budget_gib=4.)
    orig=sweep.solve
    def capture(factor,rhs,*a,**kw):
        x=orig(factor,rhs,*a,**kw)
        i=len(batches)
        obj=dict(index=i,b=audit.digest(rhs),shape=list(rhs.shape))
        def path(arm,kind):return tmp/f'{arm}-{kind}-{i}.npy'
        if not dense:
            h=factor.a.matmul(x)
            np.save(path(mode,'product'),h,allow_pickle=False)
            np.save(path(mode,'density'),x,allow_pickle=False)
        if reference:
            for method in MODES[:2]:
                y=np.load(path(method,'density'),allow_pickle=False)
                hy=np.load(path(method,'product'),allow_pickle=False)
                ay=factor.a@y
                result={}
                for tag,r in [('retained',rhs-hy),('operator',hy-ay),('total',rhs-ay)]:
                    p,e=factor.backward_errors_by_column(y,rhs,r)
                    result[tag]=dict(physical=float(p.max()),eq=float(e.max()))
                obj[method]=result
        batches.append(obj)
        return x
    sweep.solve=capture

def investigate(case):
    with tempfile.TemporaryDirectory() as name:
        tmp=Path(name)
        info={}
        for mode in MODES:
            line=subprocess.check_output([sys.executable,'-B',__file__,case,mode,name],text=True)
            info[mode]=json.loads(line)
        assert len({a['mesh'] for a in info.values()})==1
        assert len({tuple(row['b'] for row in a['batches']) for a in info.values()})==1
        assert all(a['quality'] for a in info.values())
        assert all(info[k]['backend']==('cpu' if k.startswith('dense') else 'cpu_hmatrix') for k in MODES)
        data={k:np.load(tmp/(k+'.npy'),allow_pickle=False) for k in MODES}
        ref=data['dense_direct']
        results={}
        for k,y in data.items():
            bad=np.argwhere(abs(y-ref)>1e-10*np.max(abs(ref),axis=0))
            results[k]=dict(errors=errors(y,ref),changed=errors(y,data['hier_auto']),
                  angles=[[int(i),('VV','HH')[int(j)]] for i,j in bad])
        return dict(case=case,measurements=info,results=results)
if __name__=='__main__':
    if len(sys.argv)==4:
        key,mode,tmp=sys.argv[1:]
        audit.attach=hook
        print(json.dumps(one.perform(ROOT/'base',key,mode,mode,0,Path(tmp)),allow_nan=False))
    else:
        with open('diag-'+sys.argv[1]+'.gz','xb') as out:
            rec=investigate(sys.argv[1])
            emit(out,rec)
            for k,r in rec['results'].items():print(k,r['errors'],flush=True)
