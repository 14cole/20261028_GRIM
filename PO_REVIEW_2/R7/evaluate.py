from pathlib import Path
import csv
import numpy as np

HERE=Path(__file__).resolve().parent
R1=HERE.parent/'R1'
AZ=np.arange(0,360,3)
FREQ=np.linspace(1,3,17)
def db(z):return 10*np.log10(4*np.pi*abs(z)**2+1e-100)

def data(name):
    c,r=np.load(R1/f'{name}_EFIE.npy')
    t=np.load(R1/f'{name}_PO.npy')
    get=lambda key:np.load(HERE/f'{name}_{key}.npy')
    a=get('surface')
    b=get('single')-a
    d=t-get('single')
    denom=abs(a)+abs(b)+abs(d)
    angle=np.radians(AZ)
    distance=np.zeros_like(angle)
    # Both models have a horizontal pair, so all the waterline looks are in a plane.
    features={'mesh':abs(db(get('refined'))-db(t)),
              'angle':abs(db(np.roll(t,-1,axis=1))-db(t)),
              'freq':abs(db(get('freq'))-db(t)),
              'cancellation':1-abs(t)/denom,'bounce':abs(d)/denom,
              'in_plane':np.broadcast_to(-distance[None,:,None],r.shape)}
    depth=db(r).max(axis=1,keepdims=True)-db(r)
    error=db(t)-db(r)
    u=abs(db(c)-db(r))
    assert all(np.isfinite(z).all() for z in features.values())
    return features,depth,error,u

def tally(y,a):
    return [int(q.sum()) for q in (y&a,~y&a,y&~a,~y&~a)]
def skill(values):
    tp,fp,fn,tn=values
    return tp/(tp+fn)-fp/(fp+tn)

def run():
    train,test=[data(k) for k in ['four','wing']]
    with (HERE/'scores.csv').open('w') as f,(HERE/'outcomes.csv').open('w') as g:
        w=csv.writer(f,lineterminator='\n')
        v=csv.writer(g,lineterminator='\n')
        w.writerow('pol feature threshold training_J sample low high hit false_alarm miss clear'.split())
        v.writerow('pol GHz az el depth_dB refinement_dB delta_dB feature threshold value alarm'.split())
        for p,pol in enumerate(['VV','HH']):
            feat,depth,diff,u=train
            ok=u[:,:,p]<=.5
            y=abs(diff[:,:,p][ok])>3
            candidates={}
            for key,arr in feat.items():
                z=arr[:,:,p][ok]
                cuts=np.unique(np.quantile(z,np.linspace(0,1,101)))
                candidates[key]=max((skill(tally(y,z>k)),k) for k in cuts)
            select=max(candidates,key=candidates.get)
            print(pol,'selected',select)
            for key,(J,k) in candidates.items():
                for label,(features,depth,diff,u) in zip(['four','wing'],[train,test]):
                    zz=features[key][:,:,p]
                    valid=u[:,:,p]<=.5
                    for lo,hi in [(0,10),(10,20),(20,30),(30,40),(40,np.inf),(0,np.inf)]:
                        mask=valid&(depth[:,:,p]>=lo)&(depth[:,:,p]<hi)
                        w.writerow([pol,key,k,J,label,lo,hi,*tally(abs(diff[:,:,p][mask])>3,zz[mask]>k)])
                    if label=='wing' and key==select:
                        for i,j in np.ndindex(zz.shape):
                            v.writerow([pol,FREQ[i],AZ[j],0,depth[i,j,p],u[i,j,p],diff[i,j,p],
                                        key,k,zz[i,j],int(zz[i,j]>k)])
if __name__=='__main__':run()
