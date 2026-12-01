"""New partly overlapping silhouettes in a 2-D cross section, lengths in metres."""
from pathlib import Path
DIR=Path(__file__).resolve().parent
# Clockwise loops (material or PEC on the right, air on the left).
def polygon(name,params,points):
    return [f'Segment: {name}',f'properties: {params}',*[
        ' '.join(f'{v:.12g}' for v in (*a,*b))
        for a,b in zip(points,points[1:]+points[:1])]]
def body(blocked=True):
    rim=[(-.016,0),(.021,0),(.020,-.004),(-.008,-.0055),(-.016,-.002)]
    screen=[(-.009,.00175),(.012,.00195),(.011,.00084),(-.008,.00065)]
    tooth=[(.0024,.00285),(.0009,.012),(.013,.0127),(.017,.0093)]
    lines=['Title: asymmetric PEC strip obscuring a magnetic dielectric tooth']
    lines+=polygon('rim 2','2 -20 0 0 0',rim)
    if blocked:lines+=polygon('screen 2','2 -20 0 0 0',screen)
    lines+=polygon('tooth 3','3 -20 0 1 0',tooth)
    return '\n'.join(lines+['IBCS_Resistances:','','Dielectrics:','1 3.2 -0.18 1.18 -0.055',''])
if __name__=='__main__':
    (DIR/'inputs/blocked.geo').write_text(body(True))
    (DIR/'inputs/open.geo').write_text(body(False))
