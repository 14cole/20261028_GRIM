import numpy as np
from reference import K,polygon,disk
def cases():
    rng = np.random.default_rng(81202)
    for i in range(200):
        n = 0 if i%10 < 5 else -6
        if i%5 < 2:
            family = "disk"
            p = np.array([[0.,0.],[rng.uniform(.6,12.5)/K,0.]])
        else:
            w = rng.uniform(.55,3.25)*.299792458
            h = rng.uniform(.16,.85)*w
            shear = rng.uniform(-.32,.32)*h
            if i%5==2:
                family = 'triangle'
                p = np.array([[0,0],[w*rng.uniform(.25,.75),h],[w,0],[0,0]])
            else:
                family = 'trapezoid' if i%5==3 else 'rectangle'
                l,r = (shear,w-rng.uniform(-.32,.32)*h) if i%5==3 else (0.,w)
                p = np.array([[0,0],[l,h],[r,h],[w,0],[0,0]])
            p -= p[:-1].mean(axis=0)
        yield dict(id=i,family=family,n=n,points=p.tolist())

def reference(case,level):
    p = np.array(case['points'])
    if case['family']=='disk':
        return np.sqrt(4*np.pi)*disk(p[-1,0],*[(8,9,320,10),(11,12,680,12),(15,16,1400,16)][level])
    return polygon(p,*[(7,9),(9,12),(12,14)][level])

if __name__=='__main__':
    import json
    print(json.dumps(list(cases()),indent=1))
