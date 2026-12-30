"""Deliberately position a slot lip within one nanometer of a lifted edge ray."""
from challenge import *
import runpy
first_hit=runpy.run_path(str(PRIOR/'trace.py'))['first_hit']

def target(low):
    t=slot(upper_step=5.0000004)
    t[72:,:,2]=np.where(t[72:,:,2]<.02,.0043,t[72:,:,2])
    t[12:24,:,2]=np.where(t[12:24,:,2]>0,low,t[12:24,:,2])
    return t

def run():
    el=18.
    # Leading face of the slotted barrier, at x=15 mm. The side nearer
    # the look in the submitted convention is normal to +x.
    goal=.003
    for j in range(3):
        b=prepare(target(goal))
        a=b._lift/np.sqrt(2)
        goal=a+(.015-a-.00505)*np.tan(np.deg2rad(el))
    d,p=radar_frame_basis([0.],[el],90.)
    out={}
    with (OUT/'grazing.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('offset_nm lower_z_mm method lift_mm rays visible direct_count margin_nm'.split())
        for eps in [-10.,-.1,10.]:
            t=target(goal+eps*1.e-9)
            b=prepare(t)
            rounded=b.edges_at([3.4])
            with patch.object(LowSteps,'of',staticmethod(unrounded)):
                exact=b.edges_at([3.4])
            for name,edges in [('rounded',rounded),('exact',exact)]:
                idx=np.where((abs(edges.middle[:,0])<1.e-10)&(abs(edges.middle[:,1])<1.e-10))[0]
                h=edges.low.height[0]
                s=edges.seen_from[idx]+h*1.01*np.array([0.,1.,0.])
                bias=b._occluder.bias
                clear=b._occluder._rays_clear(s,np.broadcast_to(d,s.shape),bias,None)
                hits=[first_hit(t,x[[1,2,0]],d[0][[1,2,0]],bias)[0]<0 for x in s]
                np.testing.assert_array_equal(clear,hits)
                margin=s[0,0]+(.015-s[0,1])*d[0,0]/d[0,1]-(goal+eps*1e-9)
                w.writerow([eps,(goal+eps*1e-9)*1000,name,1000*h,len(idx),sum(clear),sum(hits),margin*1e9])
                out[f'{eps:g}_'+name]=field(b,el,[3.4],edges)[:,0]
                if name=='rounded':
                    fs=[7.,3.4]
                    out[f'{eps:g}_pair']=field(b,el,fs,b.edges_at(fs))[:,1]
    with (OUT/'coalescing.csv').open('w') as fp:
        w=csv.writer(fp,lineterminator='\n')
        w.writerow('height_m rounded_m weight isolated_dB_error'.split())
        h=np.r_[0.,.0000000004,.0029999996,.0030000004,.0030000006,.0050000004]
        share=np.arange(1,len(h)+1,dtype=float)
        share/=sum(share)
        low=LowSteps.of(h)
        t=slot()
        b=prepare(t)
        e=b.edges_at([5.])
        r=e._replace(share=(e.share@e.rungs)@np.ones((1,len(h))),low=low,rungs=share[:,None])
        joint=field(b,9.,[5.],r)[:,0]
        isolated=[]
        for height in h:
            single=e._replace(low=LowSteps.of(np.full(len(e.rungs),height)))
            isolated.append(field(b,9.,[5.],single)[:,0])
        out['isolated']=np.stack(isolated)
        out['weights']=share
        out['joint']=joint
        reference=np.einsum('i,iaj->aj',share,out['isolated'])
        diff=abs(db(reference)-db(joint)).max()
        for x,y,z in zip(h,low.height@low.share,share):
            w.writerow([x,y,z,diff])
    np.savez_compressed(OUT/'graze.npz',**out)
    origin()
if __name__=='__main__':run()
