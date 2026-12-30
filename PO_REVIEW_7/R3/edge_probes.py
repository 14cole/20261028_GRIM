"""Probe rounding decisions only at the three worst residuals, holding all other fields fixed."""
import sys
import pandas as pd
from scipy.spatial.transform import Rotation
from unittest.mock import patch
from trial import old,m,settings,body,HERE
from cases import *

def probe(b,i,mode,az):
    r=b.shape.roundings
    original=r._cells
    decision=r._ends_flat
    info={}
    def cells(bends,size,kind,weight):
        name=sys._getframe(1).f_code.co_name
        if mode==name:return np.arange(len(bends)),np.arange(len(bends))
        return original(bends,size,kind,weight)
    def ends(bends,cancel):
        value=decision(bends,cancel)
        if i==1089:
            q=np.flatnonzero((r.first[bends]//3==190)&(r.second[bends]//3==488))
            assert len(q)==1
            info.update(tip_radius_m=r.radius[bends[q[0]]],tip_flat_weight=value[q[0]])
        return value
    finest=r.finest if mode!='diameter' else m._NARROW_STRIP*b.shape.extent
    with patch.object(r,'finest',finest),patch.object(r,'_cells',cells),patch.object(r,'_ends_flat',ends):
        edges=b.edges_at(F)
    with patch.object(b,'_bounces',None),patch.object(b,'edges_at',return_value=edges):
        first=old.fields(b,np.array([az]),F)[0,0,1]
    return first,dict(finest_m=finest,edge_count=len(edges.length),**info)

def run():
    rows=[]
    with np.load(HERE/'residual.npz') as archive,settings('combined'):
        for i,az,ops,modes in [(1089,37.,('base','mirror','turn'),('as_built','diameter')),
                               (1167,213.,('base','cycle'),('as_built','_ends_flat','joined'))]:
            t=old.fixture(i)[0]
            ref={}
            for op in ops:
                xyz,angle={'base':(t,az),'mirror':(t*[-1,1,1],180-az),
                    'turn':(t@Rotation.from_euler('z',33,degrees=True).as_matrix().T,az+33),
                    'cycle':(np.roll(t,1,axis=1),az)}[op]
                b=body(xyz,'combined')
                full,surface,edge,later=archive[f'{i}_{op}'][:,np.flatnonzero(AZ==az)[0],0,1]
                for mode in modes:
                    first,info=probe(b,i,mode,angle)
                    total=first+later
                    if mode=='as_built':np.testing.assert_allclose(total,full,atol=1e-12,rtol=0)
                    level=10*np.log10(4*np.pi*abs(total)**2)
                    if op=='base':ref[mode]=level
                    rows.append(dict(case=i,test=op,az_deg=az,el_deg=EL,GHz=2.,pol='HH',probe=mode,**info,
                       level_dBsm=level,delta_dB=level-ref[mode],edge_re_m=(first-surface).real,edge_im_m=(first-surface).imag))
    v=pd.DataFrame(rows)
    v.to_csv(HERE/'edge_probes.csv',index=False)
    print(v.to_string(index=False))

if __name__=='__main__':run()
