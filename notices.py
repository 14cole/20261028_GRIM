"""Rerun just the two cases reporting a warning. No timing conclusions."""
import sys
from pathlib import Path
from one import perform
from run import emit

def collect(root,key,arm):
    sys.path.insert(0,str(root))
    from ghost_backend.twod import solver
    original=solver.solve_monostatic_rcs_2d
    info={}
    def probe(*args,**kwargs):
        result=original(*args,**kwargs)
        m=result['metadata']
        info['warnings']=m.get('warnings',[])
        return result
    solver.solve_monostatic_rcs_2d=probe
    try:info['measurement']=perform(root,key,arm,'time',0,root)
    finally:solver.solve_monostatic_rcs_2d=original
    return dict(case=key,arm=arm,**info)

if __name__=='__main__':
    root,case,arm=sys.argv[1:]
    record=collect(Path(root),case,arm)
    with open('notice-'+case+'-'+arm+'.gz','xb') as out:emit(out,record)
    print(record['case'],record['arm'],record['warnings'],flush=True)
