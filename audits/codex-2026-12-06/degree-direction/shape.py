import sys,math
from pathlib import Path
kind,angle,filename=sys.argv[1:]; t=math.radians(float(angle))
verts=([(-.25,-.0125),(-.25,.0125),(.25,.0125),(.25,-.0125)] if kind=='strip' else [(-.25,-.010),(-.241,.014),(.064,.016),(.237,.009),(.25,-.013),(-.077,-.008)])
pts=[(x*math.cos(t)-y*math.sin(t),x*math.sin(t)+y*math.cos(t)) for x,y in verts]
r=[f"Title: {kind} {angle}deg automatic density"]
for i,(a,b) in enumerate(zip(pts,pts[1:]+pts[:1])):
    r+=['Segment: side%d 2'%i,'properties: 2 0 0 0 0',' '.join(f'{q:.17g}' for q in a+b)]
r+=['IBCS_Resistances:','','Dielectrics:']
Path(filename).write_text('\n'.join(r)+'\n')
