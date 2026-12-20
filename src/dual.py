"""Offline sensitivity of matched far fields to row-local residuals."""
import numpy as np
from pathlib import Path
import json

class Audit:
    def __init__(self):
        from ghost_backend.twod.formulations import regions
        rhs=regions.rhs_many
        def capture(mesh,layout,k,angles):
            self.context=(mesh,layout,k,np.asarray(angles))
            return rhs(mesh,layout,k,angles)
        regions.rhs_many=capture
        self.results={}
        self.tests=[]
    def prepare(self,fac,x,b,index):
        from ghost_backend.twod.formulations import regions,combined_regions
        from ghost_backend.twod.assembly import kernels
        mesh,l,k,angles=self.context
        assert x.shape[1]==len(angles)
        self.pol=index//2
        self.sl=slice(0,256) if index%2==0 else slice(256,361)
        mask,density=regions.exterior_projection(mesh,l)
        double=combined_regions.exterior_double_density(mesh,l)
        loads=kernels._cached_loads(mesh,k,kernels.directions(angles),mask)
        if loads is not None and 'u' in loads and (double is None or 'dn' in loads):
            u=loads['u']*(-1 if loads.get('u_negated',False) else 1)
            dn=loads.get('dn')
        else:
            u,dn=kernels.incident_loads(mesh,k,angles,element_mask=mask,retain_projection=False)
        # Recover the sparse coefficient-to-node map for complete P1 interfaces.
        j=np.arange(1,len(x)+1)[:,None]
        nodes=density(j.astype(complex)).ravel().real.astype(int)
        n=nodes>0
        sel=nodes[n]-1
        assert len(sel)==len(set(sel)) and np.all(sel<len(x))
        L=np.zeros_like(x)
        L[sel]=u[n]
        if double is not None:
            gamma=double(np.ones_like(j,dtype=complex)).ravel()
            assert np.all(gamma[~n]==0)
            L[sel]+=gamma[n,None]*dn[n]
        self.L=L
        self.z=fac._solve_lu(L,trans=1)
        self.delta=b-fac.a@x
        self.x=x
        self.parts=[]
        for i in range(2):
            for side in ('minus','plus'):
                a,num=l['dof_map'][i,side]
                self.parts.append(slice(a,a+num))
        assert sum(s.stop-s.start for s in self.parts)==len(x)
        self.tests.append(dict(channel=self.pol,form=l['polarization'],columns=x.shape[1],order=[s.start for s in self.parts],exterior=[int(sel.min()),int(sel.max())]))
    def record(self,name,v,retained,operator):
        def proj(r):return np.stack([np.einsum('ij,ij->j',self.z[s],r[s]) for s in self.parts],axis=1)
        out=self.results.setdefault(name,np.zeros((361,2,13),complex))
        block=out[self.sl,self.pol]
        block[:,0]=np.einsum('ij,ij->j',self.L,v-self.x)
        block[:,1:5]=-proj(operator)
        block[:,5:9]=-proj(retained)
        block[:,9:13]=proj(self.delta)
    def save(self,fields):
        folder=Path('dual')
        folder.mkdir()
        (folder/'checks.json').write_text(json.dumps(self.tests)+'\n')
        for name,a in self.results.items():
            diff=np.load('raw/'+name+'.npy',allow_pickle=False)-fields
            peak=abs(fields).max(axis=0)
            print(name,'projection error',max(np.max(abs(a[:,:,0]-diff)/peak,axis=0)),
                'closure',max(np.max(abs(a[:,:,1:].sum(axis=2)-diff)/peak,axis=0)),flush=True)
            np.save(folder/(name+'.npy'),a,allow_pickle=False)
