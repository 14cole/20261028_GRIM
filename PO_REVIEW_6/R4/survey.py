"""Apply the same 1,000 Round 2 geometry probes to the archived submission."""
from pathlib import Path
from unittest.mock import patch
import sys, time, resource, csv
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[1]
sys.path.insert(0,str(REPO/'PO_REVIEW_3/R2'))
import regressions as checks
from regressions import m,np,radar_frame_basis
import shapes
from shapes import inspect,fixture
assert checks.ROOT!=REPO and shapes.m is checks.m

def origin():
    for key,mod in list(sys.modules.items()):
        if key.split('.')[0] in ('GRIM_Backend','ghost_backend') and getattr(mod,'__file__',None):
            assert Path(mod.__file__).resolve().is_relative_to(checks.ROOT),key
origin()

def selection():
    with (REPO/'PO_REVIEW_2/R11/shapes.csv').open() as f:
        old={int(x['case']) for x in csv.DictReader(f) if abs(float(x['radius_error_pct']))>1.}
    assert len(old)==31
    # Two complete passes through combinations of family, nose and input style.
    # The second spreads the 80 combinations across poses and rounding states.
    first=set(range(80))
    second={80*(1+(7*j+3)%11)+j for j in range(80)}
    return old,first,second


def survey():
    old,first,second=selection()
    full=old|first|second
    print('Outline checks',len(full),'including all prior radius discrepancies',flush=True)
    with (HERE/'shapes.csv').open('w') as fp:
        start=time.perf_counter()
        for i in sorted(old)+sorted(full-old)+sorted(set(range(1000))-full):
            cpu=time.process_time()
            wall=time.perf_counter()
            if i in full:
                row=inspect(i)
            else:
                # Skip only the outline phase of the external geometry harness.
                with patch.object(shapes.rb,'find_round_body',return_value=None):
                    row=inspect(i)
                row['found']=''
            row.update(prior_radius=int(i in old),block1=int(i in first),block2=int(i in second),
                       outline_checked=int(i in full))
            row.update(cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-wall,
                       peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
            if i==min(old):
                out=csv.DictWriter(fp,fieldnames=list(row),lineterminator='\n')
                out.writeheader()
            out.writerow(row)
            if i in old or i in [0,5] or (i+1)%25==0:
                fp.flush()
                print(i+1,round(time.perf_counter()-start,2),flush=True)
    origin()
if __name__=='__main__':survey()
