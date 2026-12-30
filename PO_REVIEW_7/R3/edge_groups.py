"""Account for the remaining transformed edge differences at the worst combined looks."""
from collections import defaultdict
import sys
from unittest.mock import patch
import pandas as pd
from scipy.spatial.transform import Rotation
from trial import old,body,m,settings,HERE
from cases import *

def get(case,op,az):
    rot=Rotation.from_euler('z',33,degrees=True).as_matrix()
    t=old.fixture(case)[0]
    xyz,change,angles={'base':(t,np.eye(3),az),'turn':(t@rot.T,rot.T,az+33),
       'mirror':(t*[-1,1,1],np.diag([-1,1,1]),180-az),'cycle':(np.roll(t,1,axis=1),np.eye(3),az)}[op]
    d,P=old.radar_frame_basis(np.array([angles])%360,[EL],90.)
    undo=m.to_axis_frame(change).T@m.to_axis_frame(np.eye(3))
    b=body(xyz,'combined')
    original=m._phase_sums
    state={}
    def capture(*args):
        caller=sys._getframe(1)
        state.update(caller.f_locals)
        return original(*args)
    with patch.object(b,'_bounces',None),patch.object(m,'_phase_sums',capture):
        b.fields(d,F,workers=1)
    e=state['edges']
    seen=state['seen']
    strength=state['strength']
    weight=state['parts']@e.rungs[:,0]*state['passed'][state['behind'][0,seen],0]
    k=state['k'][0]
    phase=np.exp(1j*k*state['edge_path'])*weight*np.sinc(k*state['slant']*e.length[seen]/np.pi)
    H=strength[[0,2,2,1]].T.reshape(len(seen),2,2)*phase[:,None,None]/(2*np.pi)
    projected=np.einsum('ai,nab,bi->ni',P[0],H,P[0])
    with np.load(HERE/'residual.npz') as z:
        check=z[f'{case}_{op}'][2,np.flatnonzero(AZ==az)[0],0]
        np.testing.assert_allclose(projected.sum(0),check,rtol=0,atol=1.e-12)
    buckets=defaultdict(list)
    point=e.middle[seen]@undo
    end=point+.5*e.length[seen,None]*(e.along[seen]@undo)
    start=2*point-end
    for j in range(len(seen)):
        key=tuple(sorted((tuple(start[j].round(10)),tuple(end[j].round(10)))))
        buckets[key].append((seen[j],weight[j],projected[j,1]))
    return buckets,len(e.middle)

def run():
    choices=[(1089,37.,['mirror','turn']),(1167,213.,['cycle'])]
    rows=[]
    with settings('combined'):
        for i,az,tests in choices:
            ref,n=get(i,'base',az)
            for test in tests:
                after,k=get(i,test,az)
                for key in sorted(set(ref)|set(after)):
                    z=sum((v[2] for v in ref[key]),0j)
                    w=sum((v[2] for v in after[key]),0j)
                    mid=(np.array(key[0])+key[1])/2
                    if not (abs(z) or abs(w)):continue
                    rows.append(dict(case=i,test=test,az_deg=az,el_deg=EL,GHz=2.,pol='HH',base_pieces=n,after_pieces=k,
                        x=mid[0],y=mid[1],z=mid[2],length_m=np.linalg.norm(np.array(key[1])-key[0]),
                        base_ids=' '.join(str(v[0]) for v in ref[key] if v[1]),
                        after_ids=' '.join(str(v[0]) for v in after[key] if v[1]),
                        base_re=z.real,base_im=z.imag,after_re=w.real,after_im=w.imag,shift_m=abs(w-z)))
    df=pd.DataFrame(rows)
    df.to_csv(HERE/'edge_groups.csv',index=False)
    for (i,test),d in df.groupby(['case','test']):
        q=d[d.shift_m>1e-10]
        print(i,test,len(q),q.z.min(),q.z.max(),q.shift_m.max(),abs(sum(q.after_re-q.base_re+1j*(q.after_im-q.base_im))))
        print(q.nlargest(2,'shift_m').to_string(index=False))

if __name__=='__main__':run()
