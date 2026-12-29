"""Apply the half-power fault to a fresh in-memory copy of the dielectric
solver. Both meshes and channels see the same fault. No checkout writes."""
import inspect
import json
import textwrap
from pathlib import Path
import numpy as np
from ghost_backend.bor import dispatch,solver
from run import run
from report import errors,records
from cases import A,DB_LIMIT

def fault():
    source=textwrap.dedent(inspect.getsource(solver.solve_bor_dielectric))
    key='    pair_fields = _warn_touching_pairs((se, si), solve_warnings)'
    assert source.count(key)==1
    source=source.replace(key,key+'\n    F = np.array(F)/np.sqrt(2.)')
    namespace=dict(vars(solver))
    exec(compile(source,str(Path(__file__).with_name("damaged_solver.py")),"exec"),namespace)
    dispatch.solve_bor_dielectric=namespace['solve_bor_dielectric']
    ref=next(s for s in records('refs.jsonl') if s['name']=='can' and s['accepted'])
    ref=A*complex(ref['real'],ref['imag'])
    got=run('can')
    assert 'error' not in got
    change=max(errors(got,ref))[1]
    assert change < -DB_LIMIT
    print(json.dumps(dict(mutant=got,error_dB=change)))

if __name__=='__main__':
    fault()
