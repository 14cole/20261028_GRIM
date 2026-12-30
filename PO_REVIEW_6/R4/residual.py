"""Separate first-surface, edge and later-bounce terms in the two large mirror residuals."""
from laws import *
from unittest.mock import patch

def diagnose(i):
    t,*_=fixture(i)
    store={}
    for label,xyz,az in (('base',t,AZ),('mirror',t*[-1,1,1],180-AZ)):
        shape=m.MeshShape(m.to_axis_frame(xyz))
        shape.extent=pdist(np.unique(xyz.reshape(-1,3),axis=0)).max()
        with patch.object(m.MeshBody,'_cells_for',lambda *args:None),patch.object(m,'_split',ties.split):
            body=m.MeshBody(shape)
        full=fields(body,az,F)
        file='validation' if i==1057 else 'quartered'
        with np.load(HERE/(file+'.npz')) as z:np.testing.assert_allclose(full,z[f'{i}_{label}'],rtol=0,atol=1e-12)
        e=body.edges_at(F)
        with patch.object(body,'_bounces',None):
            first=fields(body,az,F)
            noedges=e._replace(share=np.zeros_like(e.share))
            with patch.object(body,'edges_at',return_value=noedges):
                surface=fields(body,az,F)
        store[label]=np.stack([full,surface,first-surface,full-first])
    return np.stack([store['base'],store['mirror']])

if __name__=='__main__':
    data={str(i):diagnose(i) for i in (1043,1057)}
    np.savez_compressed(HERE/'residual.npz',**data)
    with (HERE/'residual.csv').open('w') as fp:
        writer=csv.writer(fp,lineterminator='\n')
        writer.writerow('case az_deg el_deg GHz pol ref_dBsm mirror_dBsm diff_dB depth_dB total_shift_m surface_shift_m edge_shift_m later_shift_m'.split())
        for key,x in data.items():
            q=10*np.log10(4*np.pi*abs(x[:,0])**2)
            for (a,f,p),v in np.ndenumerate(q[0]):
                row=[key,AZ[a],EL,F[f],('VV','HH')[p],v,q[1,a,f,p],q[1,a,f,p]-v,q[0,:,f,p].max()-v]
                # Both co-polar fields have the same mirror sign convention.
                writer.writerow([*row,*abs(x[1,:,a,f,p]-x[0,:,a,f,p])])
    origin()
