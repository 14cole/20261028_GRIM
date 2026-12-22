"""Exercise unchanged G2D-0071 harnesses, inserting new functions only in candidate children."""
from pathlib import Path
import shutil
shutil.copytree('challenge','jury')
for file in ['run','nulls','physics','suite']:
    p=Path('jury',file+'.py')
    indent='    ' if file=='suite' else '        '
    s=p.read_text()
    key=indent+'panels.install()'
    assert s.count(key)==1
    block=['if sys.argv[1] in ("combined","tuned"):','    sys.path.insert(0,str(Path("q").resolve()))',
           '    import interval,tunedfar','    interval.install()','    tunedfar.install()']
    p.write_text(s.replace(key,key+'\n'+'\n'.join(indent+x for x in block)))
# Pressure tests also load exactly the same two new kernels.
p=Path('jury/guard.py')
s=p.read_text()
assert s.count('panels.install()')==1
p.write_text(s.replace('panels.install()', '''panels.install()
sys.path.insert(0,'q')
import interval,tunedfar
interval.install()
tunedfar.install()'''))
