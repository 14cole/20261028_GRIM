"""Repeat the round 6 contact, gap, assembly and field tests on an isolated archive."""
from pathlib import Path
import sys
import time
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
LAST=HERE.parents[1]/'PO_REVIEW_6/R2'
sys.path.insert(0,str(LAST))
import body
from body import m,checks,radar_frame_basis,origin
from targets import AZ,CASES
from ghost_backend.execution import options
options.fresh_cpu_budget=lambda **kw:1

def suite(method):
    import contacts,gaps
    current=contacts.run('base').assign(method=method)
    current.to_csv(HERE/f'{method}_contacts.csv',index=False)
    for tag,x in current.groupby('group'):
        print(method,tag,len(x),int(x.expected.sum()),'miss',sum(x.actual!=x.expected),
              'list',sum(x.actual!=x.grouped_hit), 'max mm',abs(x.loc[x.expected,'found_mm']-x.loc[x.expected,'nearest_mm']).max(),flush=True)
    # Reuse the frozen cases, without running the two obsolete experimental methods.
    from contextlib import nullcontext
    from unittest.mock import patch
    with patch.object(gaps,'trial',lambda x:nullcontext()):
        tested=gaps.test()
    tested=tested[tested.method=='base'].assign(method=method)
    tested.to_csv(HERE/f'{method}_gaps.csv',index=False)
    print(tested,flush=True)

def solid(mode):
    data={}
    style=mode if mode.startswith('union') else 'base'
    for name in CASES:
        for tag,bounce in [('one',1),('auto',None)]:
            z=body.run(name,style,bounce)
            data.update({name+'_'+tag+'_'+k:v for k,v in z.items()})
            print(mode,name,tag,z['rim_mm'],z['grouped_rim_mm'],z['cpu_s'],flush=True)
    np.savez_compressed(HERE/f'{mode}.npz',**data)

def regress(mode):
    import unittest,io
    from GRIM_Backend.tests.test_assembly_mesh import Joints
    runs=[]
    for name in unittest.defaultTestLoader.getTestCaseNames(Joints):
        stream=io.StringIO()
        start=time.process_time()
        result=unittest.TextTestRunner(stream=stream).run(Joints(name))
        runs.append(dict(method=mode,test=name,ran=result.testsRun,errors=len(result.errors),
                     failures=len(result.failures),cpu_s=time.process_time()-start))
        print(mode,name,stream.getvalue(),flush=True)
    pd.DataFrame(runs).to_csv(HERE/f'{mode}_tests.csv',index=False)
    assert all(q['ran']==1 and q['errors']==q['failures']==0 for q in runs)

if __name__=='__main__':
    origin()
    mode=sys.argv[1]
    if mode=='new':
        suite(mode)
        regress(mode)
    solid(mode)
    origin()
