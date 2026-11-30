"""20 congruent or 20 distinct closed conducting quadrilaterals in metres."""
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent

def geometry(case):
    template = np.array([[-72.,-50.],[60.,-46.],[82.,37.],[-42.,57.]])
    polygons=[]
    for row in range(4):
        for col in range(5):
            j=5*row+col
            outline=template.copy()
            if case=='distinct20':
                outline[2] += [0.8*j,-0.37*j]
                outline[0,1] -= .2*j
            t=np.array([320*col+34*(row%2),306*row+15*(col%3)])
            polygons.append((outline+t)/4096.)
    return polygons

def literal(polygons,ppw=32):
    lines=['Title: 20 irregularly spaced PEC quadrilaterals at 5 GHz']
    for i,p in enumerate(polygons):
        p=p[::-1]
        lines += [f'Segment: body{i} 2',f'properties: 2 {-ppw if ppw else 1} 0 0 0']
        lines += [' '.join(f'{v:.17g}' for v in np.r_[a,b]) for a,b in zip(p,np.roll(p,-1,axis=0))]
    return '\n'.join(lines+['IBCS_Resistances:','','Dielectrics:',''])

def parse_literal(text):
    outlines=[]
    for row in text.splitlines():
        if row.startswith('Segment:'):
            outlines.append([])
        elif len(row.split())==4:
            try:
                x,y,z,w=map(float,row.split())
            except ValueError:
                continue
            if outlines[-1]:
                assert np.allclose([x,y],outlines[-1][-1][1],atol=1.e-15,rtol=0)
            outlines[-1].append(([x,y],[z,w]))
    for o in outlines:
        np.testing.assert_allclose(o[0][0],o[-1][1],atol=1.e-15,rtol=0)
    return [np.asarray([r[0] for r in o])[::-1] for o in outlines]

def refined(polys,max_h,depth):
    out=[]
    for poly in polys:
        pts=[]
        for a,b in zip(poly,np.roll(poly,-1,axis=0)):
            n=max(1,int(np.ceil(np.linalg.norm(b-a)/max_h)))
            frac=set(np.arange(n)/n)
            for d in range(1,depth+1):
                v=.5**d/n
                frac.update((v,1-v))
            pts.extend([a+t*(b-a) for t in sorted(frac)])
        out.append(np.array(pts))
    return out

if __name__=='__main__':
    (HERE/'inputs').mkdir(exist_ok=True)
    for name in ['repeat20','distinct20']:
        polys=geometry(name)
        (HERE/'inputs'/(name+'.geo')).write_text(literal(polys))
        coords=np.vstack(polys)
        print(name,np.ptp(coords,0),np.ptp(coords,0)/(299792458/5e9))
