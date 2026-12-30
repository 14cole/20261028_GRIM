"""Control for the median filter. A real circumferential shoulder must survive."""
from geometry import *
def surface(n,h):
    t=np.arange(n)*2*np.pi/n
    p=np.stack([np.cos(t),np.sin(t),np.zeros_like(t)],axis=-1)
    rings=[(0,0),(.05,0),(.05,.15),(.05+h,.15),(.05+h,.19),(.05,.19),(.05,.55),(0,.75)]
    panels=[]
    r=np.array([p*a+[0,0,b] for a,b in rings])
    for x,y in zip(r,r[1:]):
        for i in range(n):
            a,b,c,d=x[i-1],x[i],y[i],y[i-1]
            if np.any(a!=b):panels.append([a,b,c])
            if np.any(c!=d):panels.append([a,c,d])
    return np.array(panels)
if __name__=='__main__':
    with (HERE/'collars.csv').open('w') as out:
        w=csv.writer(out,lineterminator='\n')
        w.writerow(['sides','triangles','actual_mm','stock_mm','trial_mm'])
        for n in [24,48,96]:
            for h in [.002,.015,.05]:
                t=surface(n,h)
                radii=[]
                for test in [rb.find_round_body,consensus]:
                    body=test(t)
                    radii.append(body.outline[:,0].max()*1000 if body else np.nan)
                w.writerow([n,len(t),50+1000*h,*radii])
