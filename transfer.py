"""Separate, geometrically warped controls for scale transfer."""
from cases import make, SPECS
from probe import ROOT
def shape(key):
    label=key[4:]
    a,path,unit,f,_,p=make(ROOT/'main/tools/GHOST',label)
    return a,path,unit,f,p

def heldout(key):
    import numpy as np
    from shapes import geometry
    family=key[5:]
    factor,ghz={'strips':(2.7,3.8),'magnet':(3.2,2.7),'backed':(3.3,2.15),'lip':(3.8,4.4)}[family]
    a,path,unit=geometry(ROOT/'main/tools/GHOST',family)
    assert unit=='meters'
    for seg in a['segments']:
        seg['properties'][1]=str(round(int(seg['properties'][1])*factor))
        for pt in seg['point_pairs']:
            for i in ('1','2'):
                x,y=pt['x'+i],pt['y'+i]
                pt['x'+i]=float(.94*x-.17*y+.007*np.sin(17*y))
                pt['y'+i]=float(.16*x+1.12*y+.009*np.cos(9*x))
    return a,path,unit,ghz,1
