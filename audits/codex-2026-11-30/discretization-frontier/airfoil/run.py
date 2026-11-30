"""Interface-aware grid stress test on the actual shipped 350-edge mixed-material airfoil."""
import argparse,json,resource,sys,time
from pathlib import Path
import numpy as np
import shapely
from scipy import sparse
from scipy.sparse.linalg import splu
from regions import regions,fraction_table
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'fdfd'))
from surface import build,project

p=argparse.ArgumentParser()
p.add_argument('ghz',type=float,choices=[2.5,5,15]);p.add_argument('ppw',type=int)
p.add_argument('out',type=Path);p.add_argument('--coated-control',action='store_true')
p.add_argument('--shift',type=float,default=0.327)
z=p.parse_args();root=Path(__file__).resolve().parent;z.out.mkdir(parents=True,exist_ok=False)
start=time.perf_counter()
if z.coated_control:
    assert z.ghz==2.5
    shapes,media,nedge=regions(root.parent/'fdfd/fixtures/asymmetric.geo',1.)
else:
    shapes,media,nedge=regions(root/'airfoil.geo')
media[0]=(1.,1.)
outer=shapely.union_all(list(shapes.values())).bounds
lo=np.array(outer[:2]); hi=np.array(outer[2:])
verts=np.array([lo,hi]); center=(lo+hi)/2
wl=299792458/(z.ghz*1e9); k=2*np.pi/wl; h=wl/z.ppw
half=(hi-lo)/2+1.1*wl
axes=[];stretches=[]
for j in range(2):
    count=int(np.ceil(half[j]/h))
    c=center[j]+(np.arange(-count,count+1)+z.shift*(.61 if j else 1))*h
    axes.append(c)
    w=np.clip((np.abs(c-center[j])-(half[j]-.7*wl))/(.7*wl),0,1)
    stretches.append(1-1j*28/(2*np.pi*.7)*w**3)
x,y=np.meshgrid(*axes)
sx,sy=np.meshgrid(*stretches)
cf=fraction_table(x,y,h,shapes,0,0,True)
for m,poly in shapes.items():assert abs(cf[m].sum()*h*h/poly.area-1)<1e-8
solid=shapely.contains_xy(shapes[-1],x,y)
angles=np.arange(0.,360.,2.) if z.coated_control else np.arange(-90.,90.)
dirs=np.column_stack((np.cos(np.deg2rad(angles)),np.sin(np.deg2rad(angles))))
q=np.full(angles.shape,k)
for _ in range(6):
    t=q[:,None]*h*dirs
    q-=(2*(1-np.cos(t)).sum(1)-(k*h)**2)/(2*np.sin(t)*h*dirs).sum(1)
points=np.column_stack((x.ravel(),y.ravel()))
n=x.size;idx=np.arange(n).reshape(x.shape)
links=[]
for axis in (0,1):
    if axis==0:
        sl=np.s_[:,:-1];sr=np.s_[:,1:];dx,dy=h,0.
        scale=sy[sl]/((sx[sl]+sx[sr])/2)
    else:
        sl=np.s_[:-1,:];sr=np.s_[1:,:];dx,dy=0.,h
        scale=sx[sl]/((sy[sl]+sy[sr])/2)
    F=fraction_table(x[sl]+.5*(dx-dy),y[sl]+.5*(dy-dx),h,shapes,dy,dx)
    C=fraction_table(x[sl],y[sl],h,shapes,dx,dy)
    links.append((sl,sr,scale,F,C,dx,dy))

def op(pol):
    if pol=='air':
        inactive=np.zeros(x.shape,bool); mass=1.
    elif pol=='TE':
        inactive=cf[-1]>1-1e-10
        mass=sum(cf[m]*pair[1] for m,pair in media.items())
    else:
        inactive=solid
        # Portion cut by metal lies in the virtual control volume of SW.
        mass=sum(cf[m]*pair[0] for m,pair in media.items())/np.maximum(1-cf[-1],1e-12)
    diag=np.where(inactive,1.,mass*(k*h)**2*sx*sy)
    r=[];c=[];v=[]
    blocked_links=0
    for axis,(sl,sr,sf,F,C,dx,dy) in enumerate(links):
        left=~inactive[sl];right=~inactive[sr]
        both=left&right
        if pol=='air':
            lcoef=rcoef=sf
        elif pol=='TE':
            coef=sf*sum(F[m]/pair[0] for m,pair in media.items())
            lcoef=rcoef=np.where(both,coef,0.)
        else:
            inside=C[-1]
            blocked=(inside>1e-10)
            both=both & ~blocked
            ext=np.maximum(1-inside,1e-10)
            denom=sum(C[m]*pair[1] for m,pair in media.items())
            partial=blocked & (left|right)
            # Nonconvex feature crossings require the nearest actual PEC position in
            # each direction. Integrate the material-weighted distance to that first hit.
            dL=np.ones(sf.shape); dR=dL.copy()
            effL=np.ones(sf.shape,complex);effR=effL.copy()
            ix=np.nonzero(partial)
            if len(ix[0]):
                p0=np.column_stack((x[sl][ix],y[sl][ix]));p1=p0+[dx,dy]
                lines=shapely.linestrings(np.stack([p0,p1],axis=1))
                inter=shapely.intersection(lines,shapes[-1])
                for reverse,dist,eff in [(False,dL,effL),(True,dR,effR)]:
                    u,w=(p1,p0) if reverse else (p0,p1)
                    t=np.clip(shapely.distance(shapely.points(u),inter)/h,0,1)
                    dist[ix]=np.maximum(t,1e-9)
                    shell=shapely.linestrings(np.stack([u,u+t[:,None]*(w-u)],axis=1))
                    weight=t.astype(complex)
                    for m in shapes:
                        if m>0:
                            weight+=(media[m][1]-1)*shapely.length(shapely.intersection(shell,shapes[m]))/h
                    eff[ix]=1/np.where(abs(weight)>1e-10,weight,1.)
            # A line with a metal island between two free nodes must be blocked both ways.
            blocked_links+=int(np.sum(blocked&left&right))
            plus=np.ones(x.shape);minus=plus.copy()
            plus[sl]=np.where(left,dL,1.)
            minus[sr]=np.where(right,dR,1.)
            sw=2/(plus+minus)
            common=1/np.where(abs(denom)>1e-10,denom,1.)
            lcoef=sf*sw[sl]*np.where(blocked,effL,common)
            rcoef=sf*sw[sr]*np.where(blocked,effR,common)
        diag[sl]-=np.where(left,lcoef,0)
        diag[sr]-=np.where(right,rcoef,0)
        rr,cc=idx[sl][both],idx[sr][both]
        r.extend([rr,cc]);c.extend([cc,rr]);v.extend([lcoef[both],rcoef[both]])
        for end in (0,-1):
            if axis==0: diag[:,end]-=sy[:,end]/sx[:,end]
            else:diag[end,:]-=sx[end,:]/sy[end,:]
    r.append(idx.ravel());c.append(idx.ravel());v.append(diag.ravel())
    mat=sparse.coo_matrix((np.concatenate(v),(np.concatenate(r),np.concatenate(c))),shape=(n,n)).tocsc()
    return mat,blocked_links

air,_=op('air')
schedule=build(air,x,y,h,verts,points,q[:,None]*dirs,True)
pre=time.perf_counter()-start
out={};result={}
for pol in ('TE','TM'):
    st=time.perf_counter()
    mat,cuts=op(pol)
    correction=(mat-air).tocoo()
    nz=abs(correction.data)>1e-12
    assert np.all(schedule[-1][correction.row[nz]]==1) and np.all(schedule[-1][correction.col[nz]]==1)
    lu=splu(mat,permc_spec='MMD_AT_PLUS_A')
    field,res=project(mat,lu,schedule)
    out[pol]=field
    result[pol]=dict(blocked_links_crossing_thin_core=cuts,relative_load_residual=res,sec=time.perf_counter()-st)
    del lu,mat
np.savez_compressed(z.out/'fields.npz',angles=angles,**out)
wall=time.perf_counter()-start
if z.coated_control:
    with np.load(root.parent/'fdfd/refs/asymmetric_s128.npz') as rf:
        assert np.array_equal(angles,rf['angles_deg'])
        references={p:rf[p] for p in ('TE','TM')}
else:
    with np.load(root/'refs'/f'airfoil{int(z.ghz)}.grim',allow_pickle=False) as rf:
        assert np.array_equal(angles,rf['azimuths']) and list(rf['polarizations'])==['VV','HH']
        references={p:rf['rcs_complex'][:,0,0,j] for j,p in enumerate(('TE','TM'))}
for pol,r in references.items():
    result[pol]['error_to_shipping']=float(np.max(abs(out[pol]-r))/np.max(abs(r)))
d=dict(ghz=z.ghz,ppw=z.ppw,h_mm=1000*h,gridphase=z.shift,grid_nodes=n,grid_shape=list(x.shape),
       area_m2={str(m):shapes[m].area for m in shapes},sides_checked=2*nedge,
       source_rank=schedule[2].shape[1],load_defect=schedule[5],prep_s=pre,
       wall_s=wall,rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,channels=result)
(z.out/'run.json').write_text(json.dumps(d,indent=2)+'\n')
print(z.ghz,z.ppw,n,round(wall,2),round(d['rss_mib']),[(p,result[p]['error_to_shipping']) for p in out],flush=True)
