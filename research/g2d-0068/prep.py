"""Append held-out audit fixtures to a private copy of the measurement harness."""
from pathlib import Path
import shutil
shutil.copytree('extra','challenge')
shutil.copyfile('q/specimens.py','challenge/specimens.py')
p=Path('challenge/portfolio.py')
s=p.read_text()
needle='def make(g,key):'
assert s.count(needle)==1
s=s.replace(needle,needle+'''
    if key in ('pecnear','skew400'):
        from specimens import extra_case
        return extra_case(g,key)
    if key.startswith('test_'):
        from specimens import extra_case
        _,name,f=key.split('_')
        scene,path,u,_,p=extra_case(g,name)
        return scene,path,u,float(f),p''')
p.write_text(s)
