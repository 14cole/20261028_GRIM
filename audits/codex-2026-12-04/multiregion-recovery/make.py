"""A five-sided conductor next to a separate lossy dielectric rectangle. Dimensions in metres."""
from pathlib import Path
from argparse import ArgumentParser
p=ArgumentParser()
p.add_argument('out',type=Path)
p.add_argument('--scale',type=float,default=1)
p.add_argument('--eps',default='2.4 -0.006')
p.add_argument('--mu',default='0.42 -0.001')
p.add_argument('--film-width',type=float,default=0.0007)
a=p.parse_args()
pentagon=[(-.16,-.05),(-.10,.06),(.09,.07),(.18,0),(.12,-.07)]
bar=[(.1818,-.00045),(.1818,.00045),(.1818+a.film_width,.00045),(.1818+a.film_width,-.00045)]
s=['Title: Five-sided conductor and separate lossy magnetodielectric rectangle, automatic density']
for idx, poly in enumerate((pentagon,bar)):
    for i,v in enumerate(poly):
        s.extend([f"Segment: {'conductor' if idx==0 else 'bar'}_{i} {idx+2}",
                   'properties: 2 0 0 0 0' if idx==0 else 'properties: 3 0 0 1 0',
                   ' '.join(format(x*a.scale,'.17g') for x in (*v,*poly[(i+1)%len(poly)]))])
s.extend(['IBCS_Resistances:','','Dielectrics:',f'1 {a.eps} {a.mu}',''])
a.out.write_text('\n'.join(s))
