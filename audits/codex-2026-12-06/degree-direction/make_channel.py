"""Closed asymmetric channel conductor, 5.65 m wide, at 15 GHz."""
import math
from pathlib import Path
p=[(-2.82,-.31),(-2.82,.29),(2.74,.29),(2.83,.15),(-2.64,.136),(-2.64,-.153),(2.75,-.141),(2.80,-.31)]
angle=math.radians(18)
p=[(x*math.cos(angle)-y*math.sin(angle),x*math.sin(angle)+y*math.cos(angle)) for x,y in p]
r=["Title: asymmetric channel, 15 GHz, meters"]
for i,(a,b) in enumerate(zip(p,p[1:]+p[:1])):
    r+=['Segment: facet%d 2'%i,'properties: 2 0 0 0 0',' '.join(f'{q:.17g}' for q in a+b)]
r+=['IBCS_Resistances:','','Dielectrics:']
Path('results/channel.geo').write_text('\n'.join(r)+'\n')
