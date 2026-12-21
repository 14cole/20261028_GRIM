"""Count potential repeats in successful native far integrations. Never reuse a value."""
import sys
from pathlib import Path
import numpy as np
from one import perform,sha
from run import emit

def b64(a):
    return np.asarray(a,np.float64).tobytes()

class Interactions:
    def __init__(self,q,width):
        self.q=q
        self.width=width
        self.obs={}
        self.src={}
        self.calls=[]
        self.tiles=set()
        self.duplicates=self.full=self.visits=0

    @staticmethod
    def identify(ids,pts,normals):
        keys=[b64(a)+b64(n) for a,n in zip(pts,normals)]
        return np.array([ids.setdefault(k,len(ids)) for k in keys],dtype=np.int32)

    def add(self,obs,src,on,sn,mask):
        i=self.identify(self.obs,obs,on)
        j=self.identify(self.src,src,sn)
        m=np.asarray(mask,bool)
        assert m.shape==(len(i),len(j))
        v=int(m.sum())
        packed=np.packbits(m).tobytes()
        self.calls.append((i,j,packed))
        key=(i.tobytes(),j.tobytes(),packed)
        if key in self.tiles:
            self.duplicates+=1
            self.full+=v
        self.tiles.add(key)
        self.visits+=v

    def record(self):
        seen=np.zeros((len(self.obs),len(self.src)),dtype=bool)
        for i,j,packed in self.calls:
            mask=np.unpackbits(np.frombuffer(packed,dtype='u1'),count=i.size*j.size).reshape(i.size,j.size)
            # Repeated node selectors must not clear a bit previously set.
            if mask.all():
                seen[np.ix_(i,j)]=True
            else:
                a,b=np.nonzero(mask)
                seen[i[a],j[b]]=True
        unique=int(np.count_nonzero(seen))
        assert 0<=self.full<=self.visits-unique<=self.visits
        return dict(q=self.q,width=self.width,calls=len(self.calls),repeat_calls=self.duplicates,
            pairs=self.visits,unique=unique,repeat_whole=self.full,obs=len(self.obs),src=len(self.src))

def collect(root,case):
    sys.path.insert(0,str(root))
    from ghost_backend.twod.assembly.native import far
    original=far.far_block
    groups={}
    failed=[]
    def wrapper(table,k,obs,src,weights,phi,on,sn,mask,od,s,dk,mirror,*,direct_flux=False):
        y=original(table,k,obs,src,weights,phi,on,sn,mask,od,s,dk,mirror,direct_flux=direct_flux)
        if y is None:
            failed.append(1)
            return y
        key=(np.complex128(k).tobytes(),tuple(weights.shape),b64(weights),tuple(phi.shape),b64(phi),
             tuple(map(bool,(od,s,dk,mirror,direct_flux))),tuple(a is not None for a in y),
             tuple(table.normalized_power.shape),sha(table.bounds.tobytes()),sha(table.normalized_power.tobytes()))
        if key not in groups:groups[key]=Interactions(len(weights),phi.shape[1])
        groups[key].add(obs,src,on,sn,mask)
        return y
    far.far_block=wrapper
    try:rec=perform(root,case,'trial','time',0,root)
    finally:far.far_block=original
    return dict(case=case,failed=len(failed),measurement=rec,groups=[g.record() for g in groups.values()])

if __name__=='__main__':
    with open('overlap-'+sys.argv[2]+'.gz','xb') as f:
        r=collect(Path(sys.argv[1]),sys.argv[2])
        emit(f,r)
        print(r['case'],len(r['groups']),r['failed'],sum(t['pairs'] for t in r['groups']),flush=True)
