"""Collect component models in fresh processes. Exit before operator assembly."""
from pathlib import Path
import os,sys,subprocess,json,csv
here=Path(__file__).resolve()
def collect():
    import runpy,trace_fit
    case=sys.argv[2]
    flag=sys.argv[3]
    class End(BaseException):pass
    models=[]
    def hook(hm,rec):
        call=hm.forecast_storage
        def measured(x,r,k,*a,**kw):
            d=call(x,r,k,*a,**kw)
            models.append((x.copy(),r.copy(),dict(d)))
            return d
        hm.forecast_storage=measured
        def stop(oracle,targets):
            import numpy as np
            t=targets[0]
            assert models
            assert all(np.array_equal(t.coordinates,x) and np.array_equal(t.radius,r) for x,r,d in models)
            assert len(set(str(d) for x,r,d in models))==1
            val=models[-1][2]
            print(json.dumps(dict(case=case,snapshot=rec['snapshot'],floor=int(flag),unknowns=t.n,calls=len(models),channels=len(targets),
                **{k:val[k] for k in ['operator_bytes','inverse_bytes','inverse_peak_bytes','assembly_workspace_bytes','coefficients','inverse_rank','wavenumber']})))
            raise End()
        hm._assemble=stop
    trace_fit.install=hook
    os.environ['TRACES']='{}'
    sys.argv=['run.py',os.environ['TRIAL_TREE'],case,'weighted','probe','variant=x2_1','nested_flux=1','fitseed=43']
    if flag=='65':sys.argv.append('floor65=1')
    try:runpy.run_path(str(here.with_name('run.py')),run_name='__main__')
    except End:return
    raise RuntimeError('model missing')
if __name__=='__main__':
    if sys.argv[1]=='--measure':
        collect()
    else:
        rows=[]
        for case in sorted(set(sys.argv[1:])):
            for floor in (['64','65'] if case=='speck_730_2560' else ['64']):
                data=subprocess.check_output([sys.executable,'-B',str(here),'--measure',case,floor],text=True)
                rows.append(json.loads(data.strip().splitlines()[-1]))
        w=csv.DictWriter(sys.stdout,fieldnames=rows[0],lineterminator='\n')
        w.writeheader();w.writerows(rows)
