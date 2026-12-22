import numpy as np
from shapes import geometry,FREQ
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry

def specimen(key,root):
    if key=='cards':return cards(key,root)
    if key in ('fan','fansmall'):return fan(key,root)
    scene,path,u=geometry(root,key)
    for seg in scene['segments']:
        seg['properties'][1]=str(round(int(seg['properties'][1])*2.25))
    return scene,path,u,FREQ[key],1

def cards(key,root):
    label,scale,ghz={'magnetic':('magnet',20.1,8.2),'cards':('strips',26.5,16.0)}[key]
    scene,path,u=geometry(root,label)
    for seg in scene['segments']:
        seg['properties'][1]=str(round(int(seg['properties'][1])*scale))
        for pt in seg['point_pairs']:
            for i in ('1','2'):
                x,y=pt['x'+i],pt['y'+i]
                pt['x'+i]=.94*x-.17*y+.007*float(np.sin(17*y))
                pt['y'+i]=.16*x+1.12*y+.009*float(np.cos(9*x))
    return scene,path,u,ghz,1

def fan(key,root):
    assert key in ('fan','fansmall')
    n=4980 if key=='fan' else 280
    lines=['Title: separated asymmetric test']
    for idx,(x,ps) in enumerate([(11,[(-.123,-.017),(-.045,.027),(.033,.019),(.112,.061)]),
                               (20,[(-.087,-.057),(-.002,-.086),(.083,-.059)]),
                               (10,[(-.033,.083),(.059,.127)])]):
        lines+=['Segment: sheet%d'%idx,'properties: 1 %d %d 0 0'%(n,x)]
        for a,b in zip(ps,ps[1:]):
            lines.append(' '.join('%.14g'%v for v in (*a,*b)))
        lines.append('')
    lines+=['IBCS_Resistances:','10 constant 75 -20 0 0','11 constant 18 12 0 0','20 linear 15 3 190 24','','Dielectrics:','']
    return build_geometry_snapshot(*parse_geometry('\n'.join(lines))),str(root),'meters',12. if key=='fan' else 2.75,1
