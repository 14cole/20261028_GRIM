"""Unconstrained objective signs and bounded fractions. Plant rank sign fault in scratch."""
from optmix import *
from ibc.ui_options import MIX_PERFORMANCE_METRIC_OPTIONS
import tempfile,types
def nominal(solver=ds):
    j=D['nominal']
    n=0
    maxdiff=0.
    for _,metric,direction,unit,target in MIX_PERFORMANCE_METRIC_OPTIONS:
        for pol in ('te','tm'):
            def score(x):
                db=x['worst'][metric]
                value=100*10**(db/10) if unit=='%' else db
                return target-value if direction=='at_least' else value-target
            expected=sorted((score(r),r['x']) for r in j['results'] if r['pol']==pol)
            for k in [1,2,3]:
                actual,_=study(j,k,metric,pol,target,solver)
                assert len(actual)==k
                for row,(gap,x) in zip(actual,expected):
                    assert abs(row.fractions[0]-x)<1e-10, ('winner',metric,pol,k,x,row.fractions[0])
                    diff=abs(row.score_db-gap)
                    assert diff<1e-6,('gap',metric,pol,k,diff)
                    maxdiff=max(maxdiff,diff)
                    n+=1
    for k in [1,2,3]:
        actual,_=study(j,k,'property',solver=solver)
        assert abs(actual[0].fractions[0]-.5)<1e-10 and actual[0].score_db<1e-8
    print('nominal ranks',n,'max score difference',maxdiff,'property 3/3')
def fault():
    with tempfile.TemporaryDirectory(dir='out') as folder:
        path=Path(folder)/'design_search.py'
        src=Path(ds.__file__).read_text()
        damaged=src.replace("entry = (-candidate['score'],", "entry = (+candidate['score'],")
        assert damaged!=src
        path.write_text(damaged)
        mod=types.ModuleType('ibc.optmix_fault')
        mod.__file__=str(path)
        mod.__package__='ibc'
        sys.modules[mod.__name__]=mod
        exec(compile(damaged,str(path),'exec'),vars(mod))
        try:nominal(mod)
        except AssertionError as ex:
            assert ex.args[0][0]=='winner'
            print('caught reversed heap key',ex)
        else:raise RuntimeError('fault survived')
if __name__=='__main__':
    nominal()
    fault()
