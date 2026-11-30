"""Construct fixed, uniformly subdivided reference inputs on the independent kite."""
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
for count,layers in [(28,0),(56,0),(84,0),(28,4),(56,6),(84,6)]:
 lines=[];read=False
 for raw in (root/'own-fixtures/kite-L0.geo').read_text().splitlines():
    if raw.startswith('properties:'):
        words=raw.split();words[2]='1';lines.append(' '.join(words));read=True;continue
    if raw.startswith(('Segment:','IBCS_Resistances:')):read=False
    if not read:lines.append(raw);continue
    x,y=np.array([float(v) for v in raw.split()]).reshape(2,2)
    t=np.unique(np.r_[np.arange(count+1)/count, [(.5**j)/count for j in range(1,layers+1)], [1-(.5**j)/count for j in range(1,layers+1)]])
    knots=x+(y-x)*t[:,None];knots[0]=x;knots[-1]=y
    for lo,hi in zip(knots[:-1],knots[1:]):lines.append(' '.join(format(v,'.17g') for v in [*lo,*hi]))
 (root/('own-fixtures/ref'+str(count)+(f'-g{layers}' if layers else '')+'.geo')).write_text('\n'.join(lines)+'\n')
