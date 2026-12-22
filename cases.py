"""G2D-0041 deterministic snapshot panel. Each row = family member, panel multiplier, GHz, GiB, degree."""
from pathlib import Path
import numpy as np
from shapes import geometry
# Scale controls. Unseen warped shield, magnet and fin use the transform below.
# Keep the same notch mesh rule at two budgets to separate method from size.
SPECS={
 'shield15': ('shield',21.0,13.1,3.95,1),
 'magnet10': ('magnet',13.3,6.1,2.90,1),
 'notch10': ('notch',13.6,17.0,2.85,1),
 'fin9': ('fin',10.0,16.0,5.7,1),
 'notch9': ('notch',11.6,17.,5.7,1),
 'notch9cap': ('notch',11.6,17.,2.2,1),
 'p2':('fin',1.1,3.3,3.0,2),
 'legacy':('prism',1.65,1.8,3.,1),
 'notch': ('notch',4.6,5.6,.66,1),
 'lip': ('lip',5.8,5.2,.66,1),
 'ramp': ('ramp',5.7,5.,.66,1),
 'prism': ('prism',4.07,3.,.65,1),
 'backed': ('backed',4.8,3.2,.66,1),
 'insert': ('insert',4.4,1.9,.66,1),
 'islands': ('islands',4.2,3.5,.66,1),
 'loose': ('loose',3.9,2.6,.66,1),
}
def make(root,case):
    key,scale,ghz,cap,degree=SPECS[case]
    scene,path,units=geometry(Path(root),key)
    for seg in scene['segments']:
        n=int(seg['properties'][1])
        assert n>0
        seg['properties'][1]=str(round(n*scale))
        if case in ('shield15','magnet10','fin9'):
            for p in seg['point_pairs']:
                for j in ('1','2'):
                    x,y=p['x'+j],p['y'+j]
                    p['x'+j]=.98*x+.21*y+1.3*x*y
                    p['y'+j]=-.19*x+1.04*y+.76*x*x
    return scene,path,units,ghz,cap,degree
