"""Test that reversing the optimization direction in a private copy is caught."""
import tempfile,types
from optyield_check import *
j=fdata['plans'][-1]
print('baseline',check(j,INVERSE_SCORE_YIELD,n=64,seed=81107))
with tempfile.TemporaryDirectory(dir='out',prefix='optyield_') as tmp:
    p=Path(tmp)/'design_search.py'
    src=Path(d.__file__).read_text()
    term='key=lambda i: (score_rows[5*i], i)'
    assert src.count(term)==1
    p.write_text(src.replace(term,'key=lambda i: (-score_rows[5*i], i)'))
    m=types.ModuleType('ibc.optyield_fault')
    sys.modules[m.__name__]=m
    m.__package__='ibc'
    m.__file__=str(p.resolve())
    exec(compile(p.read_text(),str(p),'exec'),vars(m))
    try:check(j,INVERSE_SCORE_YIELD,n=64,seed=81107,ds=m)
    except AssertionError as exc:print('caught',exc)
    else:raise AssertionError('Reversing ranking survived')
