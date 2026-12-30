"""Run one fresh pair with complete checks, retaining all attempts under a new directory."""
import argparse
from pathlib import Path
import json
from pair import cases,here,execute
from lips import lips
def main():
    cases.update(json.loads((here/'holdout.json').read_text()))
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('case',choices=cases.keys());p.add_argument('GHz',type=float)
    p.add_argument('--step',type=float,default=5,choices=[5,.5])
    p.add_argument('--units',choices=['meters','inches'],default='meters')
    p.add_argument('--method',choices=['graded','shared','automatic'],default='graded')
    x=p.parse_args()
    if x.GHz not in cases[x.case][-1]:p.error('select one of '+str(cases[x.case][-1]))
    from tempfile import mkdtemp
    path=Path(mkdtemp(prefix='rerun-',dir=here))
    print('Output',path)
    for cap in [8,4,2,1]:
        if x.method=='graded':
            m=lips(x.case,x.GHz,32,cap,x.units,x.step,path)
        else:
            mode='base' if x.method=='automatic' else 'match'
            m=execute(x.case,x.GHz,mode,cap,x.units,x.step,path)
        if x.method=='automatic':
            if m['status']!='complete':raise SystemExit('No certified baseline.')
            return
        if m.get('match',{}).get('signal_check'):
            print('Pair passed the change check. Check against independent fields before making an accuracy claim.')
            return
        if m.get('fill',{}).get('factor')==1:break
    raise SystemExit('No qualifying pair. Treat all outputs as diagnostics.')
if __name__=='__main__':main()
