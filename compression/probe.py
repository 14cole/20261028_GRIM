import sys,os
import trace_fit
from pathlib import Path
from runpy import run_path
root=sys.argv[1]
os.environ['TRACES']='{}'
for job in sys.argv[2:]:
    tag,mode,n,degree,seed=job.split(':')
    os.environ.update(OFFSET_TEST='1',SLIM='0',MEASURE=mode)
    sys.argv=['run.py',root,'circle_400_'+n,'weighted',tag,'variant=x2_1','fitseed='+seed,'rhs=auto']
    if degree=='C':sys.argv.append('nested_flux=1')
    try:run_path(str(Path(__file__).with_name('run.py')),run_name='__main__')
    except trace_fit.StopProbe:pass
