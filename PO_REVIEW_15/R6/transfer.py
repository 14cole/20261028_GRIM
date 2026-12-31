"""Frozen 12-cell circulation trial on the two cylinder designs."""
import sys,inspect
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'R1'),str(HERE.parent/'R4')]
import trial,candidate,flux

def execute(case):
    assert case in ('A','B')
    run=trial.run
    old=run.base
    src=inspect.getsource(old)
    candidate.cylinder(run.long,case)
    candidate.widen_disk(run.long)
    def fixed():
        text=src
        for before,after in [('abs(rings[:,0]-.016)+rings[:,1]','abs(rings[:,0]-.024)+rings[:,1]'),
                             ('count=max(2,round(span*n/12))','count=12')]:
            assert text.count(before)==1
            text=text.replace(before,after)
        ns={}
        exec(text,old.__globals__,ns)
        run.base=ns['exterior']
    trial.span12=fixed
    build=trial.adapt
    trial.adapt=lambda unused,shape:build(case,shape)
    # Fixed a priori from the A taper. Keep the two parent spaces on
    # exactly the same 12-cell mesh to separate the basis and span effects.
    flux.spaces=lambda fine:['L','T','F','Q','G']
    trial.HERE=HERE
    trial.ds.target=HERE/(case+'.npz')
    source=inspect.getsource(trial.execute).replace("ds.target=HERE/f'A_{shape}.npz'","assert ds.target.parent==HERE")
    scope=dict(vars(trial))
    exec(source,scope)
    scope['execute']('S')

if __name__=='__main__':execute(sys.argv[2])
