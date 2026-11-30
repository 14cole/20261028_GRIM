"""Coordinates are dyadic rationals to allow exact within-job shape recognition."""
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
def create(case):
    pec=[(-34,9),(-13,35),(26,18),(36,-13),(-16,-26)]
    diel=[(-28,1),(-11,27),(12,23),(30,7),(14,-27),(-20,-15)]
    array=[(x*150+17*(y%2),y*145+13*(x%3),(x+y)%2) for y in range(4) for x in range(5)]
    grid={'twenty':array,'pair':[(0,0,0),(161,73,1)],'near':[(0,0,0),(72,49,1)],
          'six':[(0,0,0),(161,73,1),(332,19,0),(18,196,1),(177,265,0),(357,227,1)],
          'six_unique':[(0,0,0),(161,73,1),(332,19,0),(18,196,1),(177,265,0),(357,227,1)],
          'overlap':[(0,0,0),(0,40,1)]}[case]
    lines=['Title: asymmetric polygons '+case]
    for j,(x,y,material) in enumerate(grid):
        points=np.array(diel if material else pec,dtype=float)
        if case=='overlap':points[:,0]*=2; points[:,1]*=.35
        if case=='six_unique': points[0]+=j*np.array([2,1])
        points=(points+np.array([x,y]))/4096
        lines.extend([f'Segment: body_{j}',f"properties: {3 if material else 2} 6 0 {material} 0"])
        for p,q in zip(points,np.roll(points,-1,axis=0)):
            lines.append(' '.join(f'{v:.17g}' for v in (*p,*q)))
    return '\n'.join(lines+['ibcs:','dielectrics:','1 3.2 -0.14 1.15 -0.03'])+'\n'
if __name__=='__main__':
    for c in ('pair','near','six','six_unique','overlap','twenty'): (root/(c+'.geo')).write_text(create(c))
