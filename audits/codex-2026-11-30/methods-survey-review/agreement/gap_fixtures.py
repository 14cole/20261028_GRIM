"""Reference geometry and feature-aware partition generator in metres."""
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
ANG=np.arange(0.,360.,2.)
D=np.array([np.cos(np.deg2rad(ANG)),np.sin(np.deg2rad(ANG))])
def loops(kind, g):
    if kind.startswith('slot'):
        first, second = loops('twin', 0.3)
        second[:, 0] += (g - 0.3)*0.001
        second[:, 1] += float(kind[4:])*0.001
        return [first, second]
    if kind=='old':
        bodies=[]
        for line in (HERE/'old.geo').read_text().splitlines():
            if line.startswith('Segment:'):bodies.append([])
            elif len(line.split())==4:
                try: bodies[-1].append([float(x) for x in line.split()[:2]])
                except ValueError: pass
        return [np.asarray(v[::-1]) for v in bodies]
    if kind=='twin':
        a=np.array([[-60,-20],[-.15,-20],[-.15,20],[-60,20.]])
        b=np.array([[.15,-15],[50,-15],[50,25],[.15,25.]])
    else:
        a=np.array([[-23,-7],[0,-8],[0,15],[-18,11.]])
        b=np.array([[g,-11],[g+22,-9],[g+28,12],[g,8.]])
    return [a*.001,b*.001]
def parts(kind,g,ghz,h,l,*,align=True):
    bodies=loops(kind,g); out=[]
    for body_id,vs in enumerate(bodies):
        knots=[]
        for a,b in zip(vs,np.roll(vs,-1,axis=0)):
            e=b-a; le=np.linalg.norm(e); ts=[0.,1.]
            if align and abs(e[0])<1.e-14 and ((body_id==0 and np.isclose(a[0],max(vs[:,0]))) or (body_id==1 and np.isclose(a[0],min(vs[:,0])))):
                other=bodies[1-body_id]
                for v in other:
                    projected=np.dot(v-a,e)/le**2
                    if abs(v[0]-a[0])<.002 and 1.e-9<projected<1-1.e-9:ts.append(projected)
            ts=sorted(ts)
            for t0,t1 in zip(ts,ts[1:]):
                n=max(1,int(np.ceil(le*(t1-t0)/(299792458./(ghz*1e9))*h)))
                fac={i/n for i in range(n+1)}
                for j in range(1,l+1):
                    y=.5**j/n;fac.update([y,1-y]);
                knots.extend(a+(t0+(t1-t0)*u)*e for u in sorted(fac) if u<1.)
        out.append(np.array(knots))
    return out

def geo(arr,n):
    lines=['Title: Two disjoint PEC bodies']
    for j,v in enumerate(arr):
        lines.extend([f'Segment: outline {chr(65+j)}',f'properties: 2 {n} 0 0 0']); vv=v[::-1]
        lines.extend(' '.join(format(z,'.17g') for z in (*a,*b)) for a,b in zip(vv,np.roll(vv,-1,axis=0)))
    return '\n'.join([*lines,'IBCS_Resistances:','','Dielectrics:',''])
