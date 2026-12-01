"""Start one fresh job with optionally instrumented unmodified or prototype assembly."""
import argparse
import importlib.util
import json
import os
import resource
import sys
import time
from pathlib import Path

if 'TEST_CPU' in os.environ:
    os.sched_setaffinity(0, {int(os.environ['TEST_CPU'])})
started=time.perf_counter()
parser=argparse.ArgumentParser()
parser.add_argument('fixture',choices=['airfoil','strip'])
parser.add_argument('mode',choices=['base','trial'])
parser.add_argument('out',type=Path)
parser.add_argument('--degree',type=int,default=2,choices=[1,2,3],help='airfoil basis order')
parser.add_argument('--profile',action='store_true')
parser.add_argument('--far-budget',action='store_true',help='count same-calibration pairwise vs tile far quadrature nodes')
args=parser.parse_args()
here=Path(__file__).resolve().parent
root=Path(os.environ['GRIM_ROOT']).resolve()
airfoil=Path(os.environ['AIRFOIL']).resolve()
sys.path.insert(0,str(root/'tools/GHOST'))
from trial import install
stats=install(args.mode,args.profile)
if args.far_budget:
    from far_budget import install as far_install
    budget=far_install()
def module(path):
    spec=importlib.util.spec_from_file_location('test_driver',path)
    mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod); return mod
if args.fixture=='strip':
    drv=module(here/'work/strip.py')
    passed=not drv.run(argparse.Namespace(root=root,out=args.out,strips=5,cells=20,order=1,ghz=2.,threads=1,instrument=False))
else:
    drv=module(here/'work/airfoil_driver.py')
    sys.argv = [str(drv.__file__),str(root),str(airfoil),'2','8',str(args.degree),'compressed',str(args.out),'--rhs','auto']
    drv.main()
    passed=json.loads(args.out.with_suffix('.json').read_text())['ok']
s=dict(mode=args.mode,fixture=args.fixture,wall_seconds=time.perf_counter()-started,
       cpu_seconds=time.process_time(),rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
       profile=args.profile,counters=stats if args.profile else {},ok=passed)
if args.far_budget:
    s['far_budget']=budget
args.out.with_suffix('.summary.json').write_text(json.dumps(s,indent=2))
print(json.dumps(s))
