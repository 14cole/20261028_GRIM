from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'reference_tools'))
from fixture import make
for name in ('junction','thin','gap'):
    payload=make(name,1,1.)[0]
    lines=payload.splitlines()
    for i,line in enumerate(lines):
        if line.startswith('properties:'):
            words=line.split()
            assert words[2]=='1'
            words[2]='0'
            lines[i]=' '.join(words)
    (root/'geometries'/f'{name}.geo').write_text('\n'.join(lines)+'\n')
