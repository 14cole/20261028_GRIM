"""Intermediate tolerances without changing any gate, plus an increased-density control."""
import os,sys,time,json,subprocess
from pathlib import Path
root=Path(__file__).resolve().parent
small=[(f'p1-{name}{suffix}',tol,48,audit) for suffix,names,audit in [('',('c3','c11'),False),('-r2',('c11','c3'),False),('-r3',('c3','c11'),False),('-audit',('c3','c11'),True)] for name in names for tol in [3e-12 if name=='c3' else 1e-11]]
large=[('large-'+name+s,tol,120,audit) for s,names,audit in [('',('stock','c11','b8'),False),('-audit',('stock','c11','b8'),True)] for name in names for tol in [dict(stock=1e-12,c11=1e-11,b8=1e-8)[name]]]
graded=[('p1-stock-r2',1e-12,48,False),('ref-grade4',1e-12,4,False),('ref-grade7',1e-12,7,False)]
for n,tol,density,audit in (large if '--large' in sys.argv else graded+small):
    requested={v for v in sys.argv[1:] if v!='--large'}
    if requested and n not in requested:continue
    f=root/'results'/(n+'.host.json')
    if f.is_file():continue
    s=time.perf_counter()
    is_ref=n.startswith('ref-grade')
    subprocess.run([sys.executable,str(root/'job.py'),n,'ref' if is_ref else 'fixed',str(tol),'1e-7' if n.startswith('large-b8') else '1e-11',str(density)]+(['--audit'] if audit else [])+(['--layers','8' if density==4 else '12'] if is_ref else []),check=True)
    f.write_text(json.dumps(dict(wall_s=time.perf_counter()-s))+'\n')
