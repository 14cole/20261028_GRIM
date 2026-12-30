"""Locate residual transformed-prediction shifts after the two fixes. No fitting."""
from cases import *
from trial import m,old,settings,body,HERE
from scipy.spatial.transform import Rotation
from unittest.mock import patch
import csv

def inspect():
    results={}
    rows=[]
    with settings('combined'),np.load(HERE/'combined.npz') as data:
        for i in ALL:
            base=data[f'{i}_base']
            tests=[op for op in ACTIONS[1:] if abs(20*np.log10(abs(data[f'{i}_{op}']/base))).max()>1.e-6]
            if not tests:continue
            origin=old.fixture(i)[0]
            transform={'base':(origin,AZ),'mirror':(origin*[-1,1,1],180-AZ),
                       'turn':(origin@Rotation.from_euler('z',33,degrees=True).as_matrix().T,AZ+33),
                       'cycle':(np.roll(origin,1,axis=1),AZ)}
            for op in ['base']+tests:
                xyz,az=transform[op]
                b=body(xyz,'combined')
                key=f'{i}_{op}'
                full=data[key]
                with patch.object(b,'_bounces',None):
                    first=old.fields(b,az,F)
                    edges=b.edges_at(F)
                    with patch.object(b,'edges_at',return_value=edges._replace(share=np.zeros_like(edges.share))):
                        surface=old.fields(b,az,F)
                results[key]=np.stack([full,surface,first-surface,full-first])
                if op=='base':continue
                delta=results[key]-results[f'{i}_base']
                a=10*np.log10(4*np.pi*abs(base)**2)
                c=10*np.log10(4*np.pi*abs(full)**2)
                for (p,f,pol),ref in np.ndenumerate(a):
                    rows.append([i,op,AZ[p],EL,F[f],('VV','HH')[pol],ref,c[p,f,pol],c[p,f,pol]-ref,
                                a[:,f,pol].max()-ref,*abs(delta[:,p,f,pol])])
    with (HERE/'residual.csv').open('w') as fp:
        writer=csv.writer(fp,lineterminator='\n')
        writer.writerow('case test az_deg el_deg GHz pol ref_dBsm level_dBsm delta_dB depth_dB full_shift_m surface_shift_m edge_shift_m later_shift_m'.split())
        writer.writerows(rows)
    np.savez_compressed(HERE/'residual.npz',**results)

if __name__=='__main__':inspect()
