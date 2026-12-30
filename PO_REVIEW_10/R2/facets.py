"""Measure corresponding bilinear panels at both span resolutions."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
R9=HERE.parents[1]/'PO_REVIEW_9'
sys.path.insert(0,str(R9/'R2/wall'))
from shape import diagonals
half=299.792458/20

def meshes():
    with np.load(R9/'R2/wall/mesh.npz') as z:
        old=z['triangles']
        mask=z['fin']
    with np.load(R9/'R2/surfaces.npz') as z:
        reverse=z['s3_reverse']
    a,b=[np.load(HERE/f'mesh_{k}.npz')['triangles'] for k in (0,1)]
    assert np.array_equal(old[~mask],reverse[~mask])
    assert len(old[~mask])==4176
    assert all(np.array_equal(x[:4176],old[:4176]) for x in (a,b))
    return {9:(old[mask],reverse[mask]),18:(a[4176:],b[4176:])}

def metadata(n,t):
    x,y=t
    a,b=diagonals(x)*1000,diagonals(y)*1000
    d=a[:,0]-b[:,0]
    P=np.stack([a[:,1]-a[:,0],b[:,0]-b[:,1]],axis=-1)
    PT=P.transpose(0,2,1)
    uv=np.linalg.solve(PT@P,-PT@d[:,:,None])
    assert uv.min()>0 and uv.max()<1
    norm=lambda z:np.linalg.norm(z,axis=-1)
    gap=norm(d+(P@uv)[:,:,0])
    sides=['flank1','flank2']*18+['aft','front']*3
    region=sides*n+['tip']*54
    kinds=np.tile(region,4)
    arm=np.repeat(np.arange(4),len(region))
    rows=pd.DataFrame(dict(span_cells=n,arm=arm,region=kinds,
         orig_mm=norm(P[:,:,0]),rev_mm=norm(P[:,:,1]),gap_mm=gap))
    def tri_stats(t):
        cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        return .5*norm(cross).sum(),np.linalg.det(t).sum()/6
    stats=[]
    for k,t in zip(['orig','rev'],(x,y)):
        area,vol=tri_stats(t)
        lengths=norm(t-np.roll(t,1,axis=1))*1000
        dia=rows[k+'_mm']
        stats.append(dict(span_cells=n,choice=k,triangles=len(t),panels=len(t)//2,area_m2=area,
            signed_volume_term_m3=vol,max_edge_mm=lengths.max(),max_diagonal_mm=dia.max(),
            long_diagonals=(dia>half).sum(),max_warp_gap_mm=gap.max()))
    return rows,pd.DataFrame(stats)

def draw(mesh):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    fig,axes=plt.subplots(2,2,figsize=(12.2,7.3),sharex=True,sharey=True,layout='constrained')
    c,s=np.cos(np.pi/15),np.sin(np.pi/15)
    for n,row in zip((9,18),axes):
        for t,ax,option in zip(mesh[n],row,('Original','Reversed')):
            x=t[:len(t)//4]*1000
            face=x[(x@np.array([-s,c,0.])>1.5).all(axis=1)]
            assert len(face)==36*n
            def plot(points,color,lw):
                poly=np.stack([points[:,:,2],points@np.array([c,s,0.])],axis=2)
                ax.add_collection(LineCollection(poly,colors=color,lw=lw))
            plot(face[:,[0,1,2,0]],'#b5c4d3',.7)
            lines=diagonals(face)
            over=np.linalg.norm(lines[:,0]-lines[:,1],axis=1)>half
            plot(lines[~over],'#155b8f',1.05)
            plot(lines[over],'#c45421',1.3)
            ax.set(xlim=(9,210),ylim=(67,174),title=f'{option}   /   {n} span cells   /   {over.sum()} of {len(over)} above λ/2')
            ax.set_aspect('equal',adjustable='box')
            ax.spines[['right','top']].set_visible(False)
            if n==18:ax.set_xlabel('Axial station (mm)')
        row[0].set_ylabel('Radial distance in fin plane (mm)')
    fig.savefig(HERE/'faces.png',dpi=155)
    plt.close(fig)

if __name__=='__main__':
    both=meshes()
    a,b=zip(*(metadata(k,t) for k,t in both.items()))
    pd.concat(a,ignore_index=True).to_csv(HERE/'panels.csv',index=False)
    table=pd.concat(b,ignore_index=True)
    table.to_csv(HERE/'geometry.csv',index=False)
    print(table.to_string(index=False))
    draw(both)
