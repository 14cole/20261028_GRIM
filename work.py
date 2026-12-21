"""Private child of the Linux frequency width investigation. Inputs are fixed in this source."""
import sys,os
from pathlib import Path
import numpy as np
from shapes import FREQ, FAMILIES, geometry

FIRST = ['notch','shield','ramp','prism','backed','offset','gap','bridge']
SECOND = ['fin','lip','strips','magnet','foil','insert','islands','loose']
BUDGET = 5.5

def setup(key):
    root = Path(os.environ['G'])
    s, directory, units = geometry(root,key)
    transform = key in SECOND and key != 'foil'
    for seg in s['segments']:
        n=int(seg['properties'][1])
        if n>0:
            seg['properties'][1]=str(max(8,round(n*(.47 if key in FIRST else .64))))
        if transform:
            for edge in seg['point_pairs']:
                for i in ('1','2'):
                    x,y=edge['x'+i],edge['y'+i]
                    edge['x'+i],edge['y'+i]=.93*x+.16*y,-.08*x+1.15*y
    return s,directory,units


def grid(key):
    f0=.116 if key=='foil' else FREQ[key]
    return [round(f0*m,6) for m in (.78,.92,1.08,1.22)]


def options():
    from ghost_backend.execution.options import automatic_options
    return dict(automatic_options(BUDGET),mesh_strategy='global',assembly_threads='auto',
                blas_threads='auto',angle_batch_size=256,rhs_compression='auto',factorization='automatic')


if __name__=='__main__':
    import run
    from ghost_backend.execution.options import fresh_cpu_budget,blas_core_budget
    assert fresh_cpu_budget()==4 and blas_core_budget()>=4
    key,tag,width=sys.argv[1:]
    assert key in FIRST + SECOND and width in ('auto','1','2','4')
    run.setup=setup
    sys.argv=['local',key,tag,','.join(map(str,grid(key))),str(BUDGET),width,'auto']
    run.run()
