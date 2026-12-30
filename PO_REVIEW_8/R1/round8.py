"""Test several solids vs one envelope and two or more GHOST panel densities."""
import time,resource
from repeat import origin,radar_frame_basis,m,HERE,sys
from models import *
import pandas as pd

def stamp():
    return time.process_time(),time.perf_counter()
def cost(t):
    return dict(cpu_s=time.process_time()-t[0],wall_s=time.perf_counter()-t[1],
                peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
def polar(a,basis):
    H=a[:,:,[0,2,2,1]].reshape(len(basis),a.shape[1],2,2)
    return np.einsum('nai,nfab,nbi->nfi',basis,H,basis).reshape(len(AZ),len(EL),-1,2)

def direct(line,f,lpd,d,basis):
    from ghost_backend.bor.dispatch import solve_monostatic_rcs_bor
    from ghost_backend.assembly.fields import bodies_from_bor_solver_result
    line=line.copy()
    mid=(line[:,1].max()+line[:,1].min())*.5
    line[:,1]-=mid
    geo=dict(title='closed outside',segment_count=1,dielectrics=[],ibcs=[],
             segments=[dict(name='surface',seg_type=2,properties=[2,-lpd,0,0,0],
             point_pairs=[dict(x1=a,y1=b,x2=c,y2=h) for (a,b),(c,h) in zip(line.tolist(),line[1:].tolist())])])
    theta,inverse=np.unique(np.round(np.rad2deg(np.arctan2(np.hypot(*d[:,:2].T),d[:,2])),9),return_inverse=True)
    out=solve_monostatic_rcs_bor(geo,[f],theta.tolist(),geometry_units='meters',workers=1,stream_budget_gb=.08)
    row=bodies_from_bor_solver_result(out)[f]
    amp=np.column_stack([row['amp_vv'],row['amp_hh'],np.zeros(len(theta))])[inverse.ravel()]
    amp*=np.exp(4j*np.pi*f/0.299792458*mid*d[:,2])[:,None]
    return polar(amp[:,None],basis)[:,:,0],out
def run(mode):
    d,basis=radar_frame_basis(AZ,EL,0.)
    data={}
    rows=[]
    for key,case in CASES.items():
        f=case[4]
        A,B,U=outlines(*case)
        for rep in (['ghost12','ghost18','ghost24'] if mode=='ghost' else (['union','flip'] if mode=='union' else ['assembly'])):
            t=stamp()
            if mode=='ghost':
                amp,out=direct(U,f,int(rep[5:]),d,basis)
                meta=out['metadata']
                first=meta['per_frequency'][0]
                info=dict(points=len(U),elements=first['mesh_elements_total'],residual=meta['residual_norm_max'],
                          condition=meta['condition_est_max'],warnings=str(meta['warnings']))
            else:
                n=40
                xyz=mesh(U,n,rep=='flip') if mode=='union' else np.concatenate([mesh(A,n),mesh(B,n)])
                shape=m.MeshShape(xyz)
                assert not shape.open_part_count and shape.part_count==(1 if mode=='union' else 2)
                body=m.MeshBody(shape,bounces=1)
                edges=body.edges_at([f])
                hit=(abs(edges.middle[:,2])<.01)&(abs(edges.along[:,2])<.1)
                effective=edges.length[hit]@edges.share[hit]@edges.rungs[:,0]
                amp=polar(body.fields(d,[f],workers=1,edges=edges),basis)[:,:,0]
                info=dict(triangles=len(xyz),joint_mm=effective*1000,side_count=n)
            data[key+'_'+rep]=amp
            rows.append(dict(case=key,GHz=f,mode=mode,rep=rep,**info,**cost(t)))
            print(rows[-1],flush=True)
        np.savez_compressed(HERE/f'{mode}_body.npz',**data)
        pd.DataFrame(rows).to_csv(HERE/f'{mode}_body.csv',index=False)
    origin()

if __name__=='__main__':run(sys.argv[1])
