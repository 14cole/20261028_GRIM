"""Recompute the numerical identity, decision trace, and independently scored changes."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
AZ=np.arange(0,360,5)
EL=np.array([-60,0,60]);POL=['VV','HH']
FREQ=[3,5,10]
FIELDS=['amp','surface','edge','one','bounce']
DATA=['native','snap','reverse','B_trial','B_plain','A_trial','C_trial','rotated','rotated_trial']
def db(x):return 10*np.log10(4*np.pi*abs(x)**2)

def read(p):
    with np.load(p) as z:return dict(z)

def labels(freq=FREQ,shift=0):
    v=np.meshgrid(AZ+shift,EL,freq,POL,indexing='ij')
    return pd.DataFrame({k:u.ravel() for k,u in zip(['az_deg','el_deg','GHz','pol'],v)})

def audit():
    votes=[]
    for name in 'ABC':
        q=read(HERE/(name+'_audit.npz'))
        n=int(q['n']);tri=q['triangles']
        assert len(tri)==n==(15072 if name=='B' else 14752)
        if name!='B':
            np.testing.assert_array_equal(q['old'],q['new'])
            continue
        old,new=q['old'],q['new']
        np.testing.assert_array_equal(q['face'][old!=new],[308,7328])
        assert old.sum()==342 and new.sum()==344
        nwall=14040
        p=np.r_[np.roll(np.arange(nwall),-nwall//4),np.roll(np.arange(nwall,n),-(n-nwall)//4)]
        # The application's axis frame is CAD (z,x,y).
        dx=abs(tri[p]-tri[:,:,[0,2,1]]*np.array([1,-1,1])).max()
        assert dx<5.e-14
        for field,count in [(old,12452),(new,12456)]:
            repeats=np.zeros(n,dtype=int)
            repeats[q['face']]=field.astype(int)
            if count==12456:np.testing.assert_array_equal(repeats[p],repeats)
            else:np.testing.assert_array_equal(np.flatnonzero(repeats[p]!=repeats),[308,3818,7328,10838])
        for row in q['rows']:
            piece,neighbor=map(int,row[:2])
            a=tri[piece];b=tri[neighbor];center=a.mean(0)
            v=a-center
            r2=np.einsum('ij,ij->i',v,v).max()
            r=np.linalg.norm(v,axis=1).max()
            idx=np.linalg.norm(v,axis=1).argmax()
            vertex=a[idx]
            # Projection on the convex neighboring triangle is this common
            # vertex if the remaining two displacements point away from the center.
            assert (b==vertex).all(axis=1).sum()==1
            assert ((b-vertex)@(center-vertex)<=0.).all()
            assert row[5]==r2==row[4] and row[3]==r*r and row[2]==r
            assert row[6]>.25*r and bool(row[7])==(r2<=r*r) and row[8]==1
            diff=(r2-r*r)/np.spacing(r*r)
            assert abs(diff)==1
            votes.append(dict(face=piece,rising_face=neighbor,radius_m=r,square_m2=r*r,
                vertex_d2_m2=r2,delta_ulp=diff,high_m=row[6],old=bool(row[7]),new=True,
                max_mesh_quarter_m=dx))
    return pd.DataFrame(votes)

def load():
    z={name:read(HERE/(name+'.npz')) for name in DATA}
    q=z['native']
    # Recover all independent tab runs, including the single frequency checks on B.
    for i,path in enumerate([ROOT/'PO_REVIEW_9/R4/po_3.npz',ROOT/'PO_REVIEW_8/R4/swept/po_3.npz',HERE.parent/'R5/po.npz']):
        x=read(path)['amp'].reshape(72,3,2)
        np.testing.assert_allclose(x,q['amp'][:,:,i],rtol=0,atol=2.e-12)
    for n,path in [('A_trial',ROOT/'PO_REVIEW_8/R2/po_3.npz'),('C_trial',ROOT/'PO_REVIEW_10/R5/po_3.npz')]:
        np.testing.assert_allclose(read(path)['amp'],z[n]['amp'],rtol=0,atol=2.e-12)
    for key in FIELDS:
        np.testing.assert_allclose(z['B_plain'][key],z['B_trial'][key],rtol=0,atol=2.e-12)
    np.testing.assert_allclose(q['one'],z['B_trial']['one'],rtol=0,atol=2.e-12)
    for name,h in z.items():
        assert h['warnings']=='[]'
        np.testing.assert_array_equal(h['GHz'],[3,5] if name=='C_trial' else FREQ)
        np.testing.assert_array_equal(h['el'],EL)
        np.testing.assert_array_equal(h['az'],AZ+2 if name.startswith('rotated') else AZ)
        np.testing.assert_allclose(h['amp'],h['surface']+h['edge']+h['bounce'],rtol=0,atol=2.e-12)
        np.testing.assert_allclose(h['one'],h['surface']+h['edge'],rtol=0,atol=2.e-12)
        if name in ('B_trial','rotated_trial','snap'):assert abs(db(h['amp'])-db(np.roll(h['amp'],18,0))).max()<1.e-6
    return z

def contrast(name,field,q,r,freq=FREQ,shift=0):
    x=labels(freq,shift)
    x['test']=name;x['field']=field
    y=db(q)
    x['first_dBsm']=y.ravel()
    x['second_dBsm']=db(r).ravel()
    x['signed_dB']=x.second_dBsm-x.first_dBsm
    x['depth_dB']=(y.max(0)-y).ravel()
    x['depth_bin']=10*(x.depth_dB//10)
    x['phase_deg']=np.angle(r/q,deg=True).ravel()
    x['shift_mm']=(abs(r-q)*1.e3).ravel()
    return x

def contrasts(z):
    parts=[]
    for name,h in z.items():
        if name=='B_plain':continue
        for key in FIELDS:
            q=h[key]
            parts.append(contrast(name,key,q,np.roll(q,-18,axis=0),h['GHz'],2 if name.startswith('rotated') else 0))
    for name in ['rotated','rotated_trial']:
        for key in FIELDS:
            q=np.roll(z['A_trial'][key],1,axis=0)
            parts.append(contrast('covariance_'+name,key,q,z[name][key],shift=2))
    for name in ['reverse','snap','B_trial']:
        parts.append(contrast('change_'+name,'amp',z['native']['amp'],z[name]['amp']))
    return pd.concat(parts,ignore_index=True)

def summary(v,by):
    rows=[]
    keys=['test','field','GHz']+by
    for i,q in v.groupby(keys):
        e=q.signed_dB.abs()
        rows.append(dict(zip(keys,i))|dict(n=len(q),over3=(e>3).sum(),over_half=(e>.5).sum(),
            over_millionth=(e>1.e-6).sum(),max_dB=e.max(),max_phase_deg=q.phase_deg.abs().max(),
            max_mm=q.shift_mm.max()))
    return pd.DataFrame(rows)

def controls(z):
    out=[]
    for name,src in [('A','PO_REVIEW_9/R1'),('B','PO_REVIEW_9/R4'),('C','PO_REVIEW_10/R5'),('rotated','PO_REVIEW_9/R1')]:
        old=pd.read_csv(ROOT/src/'levels.csv')
        for i,f in enumerate([3,5] if name=='C' else FREQ):
            t=labels([f],2 if name=='rotated' else 0)
            t['case']=name
            before,after={'A':('A_trial','A_trial'),'C':('C_trial','C_trial'),
                          'B':('native','B_trial'),'rotated':('rotated','rotated_trial')}[name]
            t['before_dBsm']=db(z[before]['amp'][:,:,i]).ravel()
            t['after_dBsm']=db(z[after]['amp'][:,:,i]).ravel()
            if f==10:
                path=HERE.parent/'R5/F871.npz' if name=='B' else ROOT/'PO_REVIEW_12/R2/n56.npz'
                d=read(path)
                assert d['GHz']==10 and d['root_edges']==264
                q=db(d['amp'])
                if name=='rotated':q=np.roll(q,1,axis=0)
                t['ref_dBsm']=q.ravel()
                t['depth_dB']=(q.max(axis=0)-q).ravel()
                t['range_dB']=np.nan;t['screened']=False
            else:
                q=old[old.GHz==f].copy()
                if name=='rotated':q.az_deg=(q.az_deg+7)%360
                q=t[['az_deg','el_deg','pol']].merge(q,on=['az_deg','el_deg','pol'],validate='one_to_one')
                assert len(q)==432
                for key in ['ref_dBsm','depth_dB','range_dB','screened']:t[key]=q[key]
                if name!='rotated':
                    np.testing.assert_allclose(t.before_dBsm,q.po_dBsm,atol=1.e-8,rtol=0)
            t['depth_bin']=10*(t.depth_dB//10)
            t['shift_dB']=t.after_dBsm-t.before_dBsm
            t['before_dB']=t.before_dBsm-t.ref_dBsm;t['after_dB']=t.after_dBsm-t.ref_dBsm
            out.append(t)
    return pd.concat(out,ignore_index=True)

def scores(v,by):
    rows=[]
    keys=['case','GHz']+by
    for i,q in v.groupby(keys):
        for selection,x in [('all',q),('screened',q[q.screened])]:
            if x.empty:continue
            b=x.before_dB.abs();a=x.after_dB.abs()
            rows.append(dict(zip(keys,i))|dict(selection=selection,n=len(x),before=(b>3).sum(),
               after=(a>3).sum(),gains=((b>3)&(a<=3)).sum(),losses=((b<=3)&(a>3)).sum(),
               improved=(a<b-1.e-6).sum(),worse=(a>b+1.e-6).sum(),largest_shift_dB=x.shift_dB.abs().max()))
    return pd.DataFrame(rows)

def fine_check(v):
    u=v[(v['case']=='B')&(v.GHz==5)].reset_index(drop=True)
    f=pd.read_csv(ROOT/'PO_REVIEW_9/R4/refined/levels.csv')
    k=['az_deg','el_deg','pol']
    joined=u.merge(f[k+['D_dBsm','C_dBsm','order_dBsm','angle_dBsm','range_dB','screened']],
        on=k,validate='one_to_one',suffixes=('','_fine'))
    assert len(joined)==432 and joined.screened_fine.sum()==420
    np.testing.assert_allclose(joined.ref_dBsm,joined.D_dBsm,atol=1.e-9)
    out=[]
    for code in ['D','C','order','angle']:
        ctrl=joined[code+'_dBsm']
        x=abs(joined.before_dBsm-ctrl)>3
        y=abs(joined.after_dBsm-ctrl)>3
        for label,mask in [('all',np.ones(len(x),bool)),('screened',joined.screened_fine)]:
            out.append(dict(grid=code,selection=label,n=mask.sum(),before=(x&mask).sum(),
                after=(y&mask).sum(),gains=(x&~y&mask).sum(),losses=(~x&y&mask).sum()))
    return pd.DataFrame(out)

def run(draw):
    trace=audit()
    z=load()
    t=contrasts(z);v=controls(z)
    timing=pd.DataFrame([dict(test=name,**{k:q[k].item() for k in ['cpu_s','wall_s','peak_MiB','n_corners',
        'n_bounces','n_free','n_traced','grouped']}) for name,q in z.items()])
    for name,d in [('trace.csv',trace),('fine.csv',fine_check(v)),('timing.csv',timing),('levels.csv.gz',t),('summary.csv',summary(t,[])),
        ('cuts.csv',summary(t,['el_deg','pol'])),('depth.csv',summary(t,['depth_bin'])),('controls.csv.gz',v),
        ('scores.csv',scores(v,[])),('score_cuts.csv',scores(v,['el_deg','pol'])),('score_depth.csv',scores(v,['depth_bin']))]:
        if draw:d.to_csv(HERE/name,index=False)
        pd.testing.assert_frame_equal(pd.read_csv(HERE/name),d,check_dtype=False,rtol=1.e-9,atol=1.e-10)
    if draw:
        from figures import plot
        plot(t,v)
    print('Verified the four endpoint ties,',len(t),'field contrasts and',len(v),'control comparisons.')

if __name__=='__main__':run('generate' in sys.argv[1:])
