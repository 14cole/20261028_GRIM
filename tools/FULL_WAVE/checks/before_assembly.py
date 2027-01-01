"""Replay the last refused two-grid aircraft run at the same reported RAM ceiling."""
from time import perf_counter
from unittest.mock import patch

from fullwave import solve,solver
from .austin import tables
from .austin_download import REV
from .metrics import report
from .prime import model,surface
from .rocket_report import read


def replay():
    previous, = [r for r in read('results/prime_audit.jsonl') if r['case']=='refused']
    assert previous['name']=='IVB' and previous['revision']==REV
    name,mesh,band = previous['name'],previous['mesh'],previous['band']
    ((g,(az,refs)),) = tables(name,band).items()
    ceiling = float(previous['reason'].split('budget ')[1].split()[0])
    options = dict(previous['options'],memory_gb=ceiling)
    messages = []
    with patch.object(solver,'_run',side_effect=AssertionError('Started a solve')) as start:
        tic = perf_counter()
        t = surface(name,mesh)*[-1.,-1.,1.]
        try:
            solve(t,[g],az,options=options,progress=messages.append,**model(name,band))
        except ValueError as exc:
            reason = str(exc)
        else:
            raise AssertionError('Expected a refusal')
        start.assert_not_called()
        assert 'exceeds available budget' in reason and sum('before assembly' in m for m in messages)==2
        report('pair preflight',tic,ghz=g,name=name,mesh=mesh,band=band,revision=REV,
               options=options,progress=messages,reason=reason,solves=start.call_count,
               previous_seconds=previous['seconds'],previous_MiB=previous['peak_MiB'])


if __name__=='__main__':
    replay()
