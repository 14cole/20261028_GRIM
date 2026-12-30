"""Normal-gap limits and a second, deeper lip. Quantify the effective upper rim."""
from body import checks,m,HERE,trial,np
import pandas as pd

def test():
    rows=[]
    for mode in ['base','ray','ribbon']:
        with trial(mode):
            for gap in [0.,.085,.7]:
                for target in ['thin','thick','stacked']:
                    h,w=52.,130.
                    d,lip=7.4,(12. if target=='thick' else 1.)
                    pieces=[checks.box([-179-gap,0,h-lip],[-gap,w,h]),
                            checks.box([0,0,0],[136,w,h+d])]
                    if target=='stacked':
                        pieces.append(checks.box([-63,0,h-6],[0,w,h-3],True))
                    t=np.concatenate(pieces)*.001
                    shape=m.MeshShape(m.to_axis_frame(t))
                    assert not shape.open_part_count and shape.part_count==len(pieces)
                    b=m.MeshBody(shape,bounces=1)
                    j=b._joints
                    f=2.8
                    limit=.1*m.rungs_of([m.C0/(f*1.e9)])[0].max()
                    fc,g=j._feet(np.array([[[h+d,0.,.5*w]]])*.001,
                                 np.array([[[-1.,0.,0.],[0.,1.,0.]]]),np.array([[[0.,-1.,0.],[1.,0.,0.]]]),
                                 np.zeros((1,2)),np.array([shape.part[12]]),limit)
                    e=b.edges_at([f])
                    z,x,_=e.middle.T
                    rim=(abs(x)<1e-10)&(abs(z-t[...,2].max())<1e-10)&(abs(e.along[:,2])>.9999)
                    length=e.length[rim]@e.share[rim]@e.rungs[:,0]
                    first=d if gap<=1000*j.play else (d+3 if target=='stacked' else np.inf)
                    rows.append(dict(method=mode,kind=target,gap_mm=gap,triangles=len(t),GHz=f,play_mm=1000*j.play,
                                 cutoff_mm=limit*1000,expected_mm=first,found_mm=fc[0,0,0]*1000,
                                 reported_gap_mm=g[0,0,0]*1000,rim_mm=1000*length))
    return pd.DataFrame(rows)

if __name__=='__main__':
    a=test()
    a.to_csv(HERE/'gaps.csv',index=False)
    print(a.to_string(index=False))
