"""Analytic first contacts. Unknown heights under each row are evaluated by the mesh."""
from body import *
from scipy.spatial.transform import Rotation
import pandas as pd


def test_rows():
    # A direct replay of the previous 17 midpoints without changing directions.
    for name,t,f,el,cut,d,gap,lip,h,w in inputs():
        yield 'prior',name,t,f,h+d,w,[(d,0.,gap,lip)],np.eye(3),np.zeros(3),np.array([.5]),-1
    rng=np.random.default_rng(6602)
    for k in range(96):
        a,b,w=rng.uniform([110.,120.,80.],[260.,230.,180.])
        f=rng.uniform(1.,10.)
        cut=100*m.rungs_of([m.C0/(f*1.e9)])[0].max()
        h=95.
        upper=checks.box([0,0,0],[b,w,h],bool(k%2))
        others=[]
        slabs=[]
        # Sloped, thin, and paired shelves. Their full width is in contact when
        # the prescribed normal separation falls within geometric play.
        for j in range(1+int(k%4==3)):
            center=cut*(rng.uniform(.2,1.25) if j==0 else 1.55)
            slope=rng.uniform(-.22,.22)*cut
            gap=[0.,.085,.7,0.,.085,.7,0.,.085][k%8] if j==0 else 0.
            lip=rng.uniform(.15,.52)
            # Keep the second slab completely disjoint from the first.
            if j:
                center=slabs[0][0]+.43*cut+lip+1.
                slope=slabs[0][1]
            t=checks.box([-a,0,h-center-lip],[-gap,w,h-center],not bool(k%2))
            t[...,2]-=slope*(t[...,1]/w-.5)
            others.append(t)
            slabs.append((center,slope,gap,lip))
        R=Rotation.random(random_state=rng).as_matrix()
        shift=rng.uniform(-100,100,3)
        t=(np.concatenate([upper,*others])@R.T+shift)*.001
        yield 'random','r%02d'%k,t,f,h,w,slabs,R,shift,(np.arange(4)+.5)/4,0


def run(mode):
    rows=[]
    with trial(mode):
        for group,name,t,f,h,w,slabs,R,shift,places,idx in test_rows():
            shape=m.MeshShape(m.to_axis_frame(t))
            assert not shape.open_part_count and shape.part_count==len(slabs)+1
            j=m.MeshBody(shape,bounces=1)._joints
            def frame(a):return m.to_axis_frame(np.asarray(a,dtype=float)@R.T)
            points=m.to_axis_frame((np.array([[0.,p*w,h] for p in places])@R.T+shift)*.001)
            into=frame([[0.,0.,-1.],[1.,0.,0.]])
            normals=frame([[-1.,0.,0.],[0.,0.,1.]])
            part=np.array([shape.part[idx]])
            def calc(F):
                limit=.1*m.rungs_of([m.C0/(F*1.e9)])[0].max()
                st=time.process_time()
                foot,gap=j._feet(points[None],into[None],normals[None],np.zeros((1,2)),part,limit)
                return limit*1000,foot[0,:,0]*1000,gap[0,:,0]*1000,(time.process_time()-st)/len(places)
            cut,solo,normal,cpu=calc(f)
            _,batch,_,_=calc(1.)
            for i,p in enumerate(places):
                valid=sorted((c+s*(p-.5),gap) for c,s,gap,lip in slabs if gap<=j.play*1000)
                distance,exactgap=valid[0] if valid else (np.inf,np.inf)
                expected=distance<=cut
                rows.append(dict(group=group,case=name,fraction=p,triangles=len(t),GHz=f,
                    slabs=len(slabs),cut_mm=cut,play_mm=j.play*1000,nearest_mm=distance,
                    initial_gap_mm=slabs[0][2],thickness_mm=slabs[0][-1],
                    expected=expected,method=mode,actual=solo[i]<=cut,found_mm=solo[i],
                    actual_gap_mm=normal[i],expected_gap_mm=exactgap,largest_batch_mm=batch[i],
                    grouped_hit=batch[i]<=cut,cpu_s=cpu))
    return pd.DataFrame(rows)

if __name__=='__main__':
    result=pd.concat([run(mode) for mode in ('base','ray','ribbon')],ignore_index=True)
    result.to_csv(HERE/'contacts.csv',index=False)
    for (g,meth),a in result.groupby(['group','method']):
        ok=a[a.expected&a.actual]
        print(g,meth,len(a),a.expected.sum(),(a.expected&~a.actual).sum(),(~a.expected&a.actual).sum(),
              abs(ok.nearest_mm-ok.found_mm).max(),(a.actual!=a.grouped_hit).sum(),a.cpu_s.sum(),flush=True)
