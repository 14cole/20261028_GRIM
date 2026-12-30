"""Reconstruct frozen and globally refined bare comparisons. No field solves."""
from pathlib import Path
import sys
from functools import lru_cache
import numpy as np
import pandas as pd
from control import HERE,mesh,geometry
OLD=HERE.parents[1]/'PO_REVIEW_9'
R11=HERE.parents[1]/'PO_REVIEW_11'
AZ=np.arange(0,360,5)
EL=np.array([-60.,0.,60.])
GRIDS={'B527':(32,True),'F641':(40,True),'F756':(48,True),'F871':(56,True),
       'B657':(40,False),'B789':(48,False),'B922':(56,False),'A905':(56,'aft'),
       'C775':(56,'cylinder'),'O623':(56,'ogive')}
PAIRS=[('B527','F641'),('F641','F756'),('F756','F871'),('B527','F871'),
       ('B527','B657'),('B657','B789'),('B789','B922'),('B527','B922'),
       ('F641','B657'),('F756','B789'),('F871','B922'),
       ('F871','A905'),('A905','B922'),('B527','C775'),('B527','O623'),
       ('C775','F871'),('O623','F871')]

def db(z):return 10*np.log10(4*np.pi*abs(z)**2)
def phase(x,y):return np.angle(x/y,deg=True)
def pair(s):
    assert s.shape==(96,18,3,2)
    w=s[:49].copy()
    w[1:48]+=s[95:48:-1]
    return w

def controls():
    with np.load(OLD/'R5/smooth_10_12.npz') as q:
        v=q['amp']
        assert int(q['intervals'])==1019
    with np.load(R11/'R2/cfie_10_12.npz') as q:
        m=q['increments']
        np.testing.assert_allclose(m.sum(0),v[0],atol=2.e-13,rtol=1.e-10)
    with np.load(R11/'R2/efie_10_12.npz') as q:
        assert int(q['intervals'])==1019
        e=q['amp']
    with np.load(R11/'R1/rim12.npz') as q:
        h=np.tile(q['amp'],(72,1,1))
        assert int(q['n'])==1320
    z=np.stack((v,e,h))
    assert np.ptp(db(z),0).max()<.146 and np.ptp(phase(z,v),0).max()<.443
    return z,np.pad(m,((0,49-len(m)),(0,0),(0,0)))

@lru_cache(maxsize=4)
def regular(n):
    return mesh.make(n,96)[0]

def load(name,n,frozen,logs):
    direct=name=='B657'
    source=R11/'R3/shell_40_10.npz' if direct else HERE/(('frozen' if frozen else 'uniform')+str(n)+'.npz')
    if isinstance(frozen,str):source=HERE/(frozen+'.npz')
    p,i=geometry(n,frozen)
    M,L=p.shape[:2]
    assert M==96 and L==int(name[1:])
    # Exact common aft portion and identical remaining panels on each matched pair.
    base=regular(32)
    global_grid=regular(n)
    if frozen=='aft':
        # Recover every endpoint by independently walking all original aft panels.
        root=mesh.profile(32)[1]
        z=0
        for h in range(68):
            old=base[:,h]
            if root-1<=h<=root+32:
                np.testing.assert_array_equal(p[:,z],old)
                z+=1
            else:
                np.testing.assert_array_equal(p[:,z,:2],old[:,:2])
                np.testing.assert_array_equal(p[:,z+1,2:],old[:,2:])
                np.testing.assert_allclose(p[:,z,2:],.5*(old[:,[1,0]]+old[:,2:]),rtol=0.,atol=2.e-16)
                np.testing.assert_array_equal(p[:,z,[3,2]],p[:,z+1,:2])
                z+=2
        assert z==102
    elif frozen:
        np.testing.assert_array_equal(p[:,:68],base[:,:68])
        assert np.all(p[:,67,3,2]==.254)
    else:
        np.testing.assert_array_equal(p,global_grid)
    before=np.count_nonzero(p[0,:,0,2]<.254)
    after=np.count_nonzero(global_grid[0,:,0,2]<.254)
    # The taper is a linear frustum, and the cylinder remains straight.
    # Their subdivisions leave the same polygonal surface in place.
    ring=p[:, :before+1, 0]
    mask=ring[0,:,2]>0.
    np.testing.assert_allclose(np.linalg.norm(ring[:,mask,:2],axis=2),
                               mesh.skin(ring[:,mask,2]),rtol=0.,atol=2.e-16)
    assert np.all(np.diff(ring[0,~mask,0])>0)
    np.testing.assert_allclose(np.linalg.norm(ring[:,~mask,:2],axis=2).max(1),
                               .1016*2/3,atol=2.e-16,rtol=0.)
    if frozen=='cylinder':
        np.testing.assert_array_equal(p[:,before:647],global_grid[:,after:698])
        np.testing.assert_array_equal(p[:,647:],base[:,399:])
    elif frozen=='ogive':
        np.testing.assert_array_equal(p[:,:399],base[:,:399])
        np.testing.assert_array_equal(p[:,399:],global_grid[:,698:])
    else:
        np.testing.assert_array_equal(p[:,before:],global_grid[:,after:])
    with np.load(source) as q:
        assert q['meridian']==L and q['M']==M and int(q['n'])==n and q['GHz']==10
        assert q['panels']==M*L and q['unknowns']==M*(2*L-1)
        np.testing.assert_array_equal(q['az'],AZ)
        np.testing.assert_array_equal(q['el'],EL)
        np.testing.assert_array_equal(q['rule'],[2,4,6])
        np.testing.assert_allclose(q['coordinates'],p[0],atol=2.e-14,rtol=1.e-13)
        if direct:
            w=pair(q['modes'])
            assert q['symmetry'].max()<1.e-9
            disk=0
        else:
            assert int(q['drive_order'])==4 and q['frozen'].item()==frozen
            np.testing.assert_array_equal(q['indices'],i[0])
            assert q['disk_bytes']==49*(2*L-1)**2*16
            disk=int(q['disk_bytes'])
            w=q['orders']
        v=q['bare']
        np.testing.assert_allclose(v,np.tile(w.sum(0),(4,1,1)),atol=1.e-13,rtol=1.e-10)
        np.testing.assert_allclose(v,np.roll(v,3,axis=0),atol=1.e-11,rtol=1.e-8)
        assert q['diag'][:,1].max()<1.e-10 and w.shape==(49,18,3,2)
        delta=delta_modes=phase_error=np.nan
        if name=='B527':
            with np.load(OLD/'R5/full_10_dense.npz') as ref:
                delta=abs(v-ref['bare']).max()
                phase_error=abs(phase(v,ref['bare'])).max()
                assert delta<1.e-10
            with np.load(R11/'R4/mirror_32_246.npz') as ref:
                delta_modes=abs(w-pair(ref['modal'])).max()
                assert delta_modes<1.e-10
        if name=='B789':
            with np.load(OLD/'R5/axial/bare_48.npz') as ref:
                delta=abs(v-ref['bare']).max()
                phase_error=abs(phase(v,ref['bare'])).max()
                assert delta<1.e-10
        logs.append(dict(grid=name,meridian=L,aft=before,forward=L-before,panels=M*L,unknowns=M*(2*L-1),
            max_aft_mm=1000*np.linalg.norm(p[0,:before,3]-p[0,:before,0],axis=1).max(),
            max_forward_mm=1000*np.linalg.norm(p[0,before:,3]-p[0,before:,0],axis=1).max(),
            cpu_s=float(q['cpu_s']),elapsed_s=float(q['wall_s']),peak_MiB=float(q['peak_MiB']),disk_bytes=disk,
            condition=q['diag'][:,0].max(),residual=q['diag'][:,1].max(),mode9_condition=q['diag'][9,0],
            archived=direct,max_control_shift_m=delta,max_control_phase_deg=phase_error,
            max_control_order_shift_m=delta_modes))
    return v,w

def level_table(name,v,w,r,q):
    x,y,z=np.meshgrid(AZ,EL,['VV','HH'],indexing='ij')
    t=pd.DataFrame(dict(grid=name,GHz=10.,az_deg=x.ravel(),el_deg=y.ravel(),pol=z.ravel()))
    def col(k,val):t[k]=val.ravel()
    ref=db(r[0])
    col('smooth_dBsm',ref)
    col('minimum_dBsm',db(r).min(0))
    col('maximum_dBsm',db(r).max(0))
    col('range_dB',np.ptp(db(r),0))
    col('range_deg',np.ptp(phase(r,r[0]),0))
    col('depth_dB',ref.max(1,keepdims=True)-ref)
    t['depth_bin']=10*(t.depth_dB//10)
    col('level_dBsm',db(v))
    col('delta_dB',db(v)-ref)
    col('phase_deg',phase(v,r[0]))
    col('abs_mm',1000*abs(v-r[0]))
    col('worst_dB',abs(db(v)-db(r)).max(0))
    col('order9_real_mm',np.tile(w[9].real,(4,1,1))*1000)
    col('order9_imag_mm',np.tile(w[9].imag,(4,1,1))*1000)
    col('order9_shift_mm',np.tile(abs(w[9]-q[9]),(4,1,1))*1000)
    t['over3']=abs(t.delta_dB)>3
    t['over_half']=abs(t.delta_dB)>.5
    return t

def contrasts(d,data):
    rows=[];contrib=[];details=[]
    for first,second in PAIRS:
        a,x=data[first];b,y=data[second]
        shift=1000*(y-x)
        np.testing.assert_allclose(shift.sum(0),1000*(b-a)[:18],atol=1.e-10)
        m=d[d.grid==first].reset_index(drop=True)
        n=d[d.grid==second].reset_index(drop=True)
        e=m[['GHz','az_deg','el_deg','pol','smooth_dBsm','depth_dB','depth_bin']].copy()
        e['first']=first;e['second']=second
        for label,q in [('first',m),('second',n)]:
            e[label+'_dBsm']=q.level_dBsm
            e[label+'_error_dB']=q.delta_dB
            e[label+'_phase_deg']=q.phase_deg
            e[label+'_over3']=q.over3
        e['change_dB']=n.level_dBsm-m.level_dBsm
        e['change_deg']=phase(b,a).ravel()
        e['change_mm']=abs(b-a).ravel()*1000
        e['mesh_range_dB']=abs(m.level_dBsm-n.level_dBsm)
        e['joined_range_dB']=np.maximum.reduce([m.level_dBsm,n.level_dBsm,m.maximum_dBsm])-np.minimum.reduce([m.level_dBsm,n.level_dBsm,m.minimum_dBsm])
        e['first_abs_mm']=m.abs_mm
        e['second_abs_mm']=n.abs_mm
        e['gained']=m.over3&~n.over3
        e['lost']=~m.over3&n.over3
        e['worse']=abs(n.delta_dB)>abs(m.delta_dB)+1.e-8
        e['complex_worse']=n.abs_mm>m.abs_mm+1.e-8
        details.append(e)
        for j,el in enumerate(EL):
            for k,pol in enumerate(('VV','HH')):
                v=shift[:,0,j,k]
                L=np.argmax(abs(v))
                entry=dict(first=first,second=second,az_deg=0.,el_deg=el,pol=pol)
                rows.append(dict(**entry,full_mm=abs(v.sum()),leading_order=L,leading_mm=abs(v[L]),
                    mode9_mm=abs(v[9]),share9=abs(v[9])/abs(v).sum(),other_mm=abs(v.sum()-v[9])))
                for idx,h in enumerate(v):
                    contrib.append(dict(**entry,order=idx,shift_mm=abs(h),real_mm=h.real,imag_mm=h.imag))
    return pd.DataFrame(rows),pd.DataFrame(contrib),pd.concat(details,ignore_index=True)

def section_changes(data):
    # A two-factor test of whether updating each section separately is additive.
    base,cy,og,both=[data[key][0] for key in ('B527','C775','O623','F871')]
    total=both-base
    C=cy-base
    O=og-base
    interaction=total-C-O
    np.testing.assert_allclose(interaction,both-cy-(og-base),atol=1.e-14)
    x,y,z=np.meshgrid(AZ,EL,['VV','HH'],indexing='ij')
    t=pd.DataFrame(dict(GHz=10.,az_deg=x.ravel(),el_deg=y.ravel(),pol=z.ravel()))
    for key,v in [('cylinder',C),('ogive',O),('both',total),('interaction',interaction)]:
        t[key+'_real_mm']=v.real.ravel()*1000
        t[key+'_imag_mm']=v.imag.ravel()*1000
        t[key+'_mm']=abs(v.ravel())*1000
    t['cylinder_larger']=t.cylinder_mm>t.ogive_mm
    t['opposing']=(C*O.conjugate()).real.ravel()<0
    return t

def run(draw):
    logs=[]
    r,q=controls()
    data={name:load(name,n,frozen,logs) for name,(n,frozen) in GRIDS.items()}
    d=pd.concat([level_table(name,*v,r,q) for name,v in data.items()],ignore_index=True)
    rows,contrib,details=contrasts(d,data)
    assert len(d)==432*len(GRIDS) and len(details)==432*len(PAIRS)
    peak=lambda x:abs(x).max()
    rms=lambda x:np.sqrt(np.mean(x**2))
    def grouped(by):
        return d.groupby(by).agg(n=('grid','size'),over3=('over3','sum'),over_half=('over_half','sum'),
            max_error_dB=('delta_dB',peak),max_phase_deg=('phase_deg',peak),worst_control_dB=('worst_dB','max'),
            rms_mm=('abs_mm',rms)).reset_index()
    def shifts(by):
        return details.groupby(by).agg(n=('change_dB','size'),changed_over3=('change_dB',lambda x:sum(abs(x)>3)),
            changed_over_half=('change_dB',lambda x:sum(abs(x)>.5)),joint_over_half=('joined_range_dB',lambda x:sum(x>.5)),
            gained=('gained','sum'),lost=('lost','sum'),
            worse=('worse','sum'),complex_worse=('complex_worse','sum'),max_dB=('change_dB',peak),
            max_deg=('change_deg',peak),rms_mm=('change_mm',rms)).reset_index()
    tables={'levels.csv.gz':d,'cuts.csv':d[d.az_deg==0].reset_index(drop=True),'summary.csv':grouped(['grid']),
        'depth.csv':grouped(['grid','depth_bin']),'timing.csv':pd.DataFrame(logs),'attribution.csv':rows,
        'harmonics.csv.gz':contrib,'pairs.csv.gz':details,'changes.csv':shifts(['first','second']),
        'change_depth.csv':shifts(['first','second','depth_bin']),
        'sections.csv.gz':section_changes(data)}
    for key,t in tables.items():
        if draw:t.to_csv(HERE/key,index=False)
        pd.testing.assert_frame_equal(pd.read_csv(HERE/key),t,check_dtype=False,rtol=1.e-9,atol=1.e-10)
    if draw:
        from plots import curves,harmonics
        curves(d,['B527','F641','F756','F871'],'frozen.png')
        curves(d,['B527','B657','B789','B922'],'uniform.png')
        curves(d,['F756','B789','F871','B922'],'aft.png')
        curves(d,['F871','A905','B922'],'trace.png')
        curves(d,['B527','C775','O623','F871'],'sections.png')
        harmonics(contrib)
    print('Verified aft and forward geometry, all angular pairs, archives and',len(d),'levels and',len(details),'paired changes.')

if __name__=='__main__':run('generate' in sys.argv[1:])
