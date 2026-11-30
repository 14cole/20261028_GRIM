"""Unsplit primitive inputs: notched polygon, two open strips, ordinary smooth-sided ring."""
import numpy as np
from pathlib import Path
p=Path(__file__).resolve().parent/'fixtures'
rotation=np.array([[.933,-.359],[.359,.933]])
def geo(name,groups,density):
    lines=[f'Title: {name} original CAD primitives']
    for j,xy in enumerate(groups):
        xy=np.array(xy)@rotation.T+np.array([.027,.016])
        lines.extend([f'Segment: boundary-{j}',f'properties: 2 {density} 0 0 0'])
        for a,b in zip(xy[:-1],xy[1:]):lines.append(' '.join(f'{x:.17g}' for x in [*a,*b]))
    lines+=['IBCS_Resistances:','','Dielectrics:','']
    (p/(name+'.geo')).write_text('\n'.join(lines))
for n in [0,2]:
    half_gap=.00018
    notch=[(-.012,-.009),(-.012,.009),(-half_gap,.009),(-half_gap,-.002),(half_gap,-.002),(half_gap,.009),(.012,.009),(.012,-.009),(-.012,-.009)]
    geo(f'notch-primitive-n{n}',[notch],n)
    geo(f'strips-primitive-n{n}',[[(-.012,0),(-half_gap,0)],[(half_gap,0),(.015,0)]],n)
