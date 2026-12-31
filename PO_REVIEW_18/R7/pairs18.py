"""Pair external A and C solves and score signed design differences."""
from pathlib import Path
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
FREQ={'low':9.9999,'center':10.,'high':10.0001}
BASES=['T8','T8c','T12','L12','G12']
TESTS=['plain','W1']
KEY=['az_deg','el_deg','pol']
MASK=['eligible','fit_eligible','four_eligible','four_stable','cross','four_cross']
REF=['F871','S24','fit16','fit24']
GROUP=['tag','GHz','method','variant']

def check(x,y):
    np.testing.assert_allclose(x,y,atol=2.e-9,rtol=0.)

def equal(x,y):
    np.testing.assert_array_equal(x,y)

def depth(x):
    a=np.asarray(x).reshape(72,3,2)
    return (a.max(0)-a).ravel()

def match(q):
    equal(q.az_deg,np.repeat(np.arange(0,360,5),6))
    equal(q.el_deg,np.tile(np.repeat([-60,0,60],2),72))
    equal(q.pol,np.tile(['VV','HH'],216))

def load(folder):
    """Check every reference and mask against the reference-only study."""
    src=folder.parent
    b=pd.read_csv(src/'R2/paired.csv.gz')
    match(b)
    h=pd.read_csv(src/'R2/neighbor_pairs.csv.gz')
    ref={}
    for name in ['plain','w1']:
        v=h[h.method==name].reset_index(drop=True)
        match(v)
        equal(v[MASK],b[MASK])
        ref[name]=v
    for name in REF:
        check(b[name+'_change_dB'],b[name+'_C_dBsm']-b[name+'_A_dBsm'])
    for short,label in [('plain','F871'),('w1','fit16')]:
        for c in 'AC':check(ref[short]['center_'+c+'_dBsm'],b[label+'_'+c+'_dBsm'])
    # Recompute qualification with the original center-frequency controls only.
    for names,flag in [(['F871','S24'],'eligible'),(['fit16','fit24'],'fit_eligible')]:
        x,y=names
        mask=np.ones(432,bool)
        for c in 'AC':
            k='_'+c+'_dBsm'
            mask &= abs(b[x+k]-b[y+k]).to_numpy()<=.5
        a,d=[b[f+'_change_dB'] for f in names]
        equal(mask&(a*d>0)&(abs(a)>.5)&(abs(d)>.5),b[flag])
    q={}
    for case,n in [('A',4),('C',5)]:
        v=pd.read_csv(src/f'R{n}/levels.csv.gz')
        v=v[v.variant.isin(TESTS)]
        assert set(v['case'])=={case} and len(v)==len(BASES)*len(TESTS)*len(FREQ)*432
        for (tag,k,variant),g in v.groupby(['tag','method','variant'],sort=False):
            g=g.reset_index(drop=True)
            match(g)
            check(g.GHz,FREQ[tag])
            equal(g.region,b.region)
            check(g.ref_dBsm,ref['plain'][tag+'_'+case+'_dBsm'])
            check(g.fit_dBsm,ref['w1'][tag+'_'+case+'_dBsm'])
            check(g.depth_dB,depth(g.ref_dBsm))
            check(g.delta_dB,g.level_dBsm-g.ref_dBsm)
            check(10*np.log10(4*np.pi*abs(g.real_m+1j*g.imag_m)**2),g.level_dBsm)
            check(g.level_dBsm,np.tile(g.level_dBsm.to_numpy()[:108],4))
            q[case,tag,k,variant]=g
    return b,ref,q

def compare(x,prefix,ra,rc):
    """Compare to one choice of quadrilateral prescription at this frequency."""
    a=x.A_dBsm-ra
    c=x.C_dBsm-rc
    base=rc-ra
    delta=x.change_dB-base
    check(delta,c-a)
    levels=(abs(a)<=3.)&(abs(c)<=3.)
    x[prefix+'A_error_dB']=a
    x[prefix+'C_error_dB']=c
    x[prefix+'change_dB']=base
    x[prefix+'error_dB']=delta
    x[prefix+'abs_dB']=abs(delta)
    x[prefix+'right']=x.change_dB*base>0.
    x[prefix+'over3']=abs(delta)>3.
    x[prefix+'over_half']=abs(delta)>.5
    x[prefix+'level_pass']=levels
    x[prefix+'pass_wrong']=levels&~x[prefix+'right']
    x[prefix+'pass_miss']=levels&x[prefix+'over3']
    x[prefix+'weak']=abs(base)<=.5

def gains(x,prefix,y):
    """Compare with the ordinary trial against an unchanged control."""
    x[prefix+'gain']=y[prefix+'over3']&~x[prefix+'over3']
    x[prefix+'loss']=~y[prefix+'over3']&x[prefix+'over3']
    x[prefix+'sign_gain']=~y[prefix+'right']&x[prefix+'right']
    x[prefix+'sign_loss']=y[prefix+'right']&~x[prefix+'right']

def pairs(b,ref,q):
    v=[]
    for tag,f in FREQ.items():
        for k in BASES:
            for variant in TESTS:
                x=b[KEY+['region']+MASK].copy()
                x['tag']=tag
                x['GHz']=f
                x['method']=k
                x['variant']=variant
                for c in 'AC':
                    t=q[c,tag,k,variant]
                    x[c+'_dBsm']=t.level_dBsm
                    x['ordinary_'+c+'_dBsm']=t.ref_dBsm
                    x['fit_'+c+'_dBsm']=t.fit_dBsm
                    x[c+'_depth_dB']=t.depth_dB
                    x[c+'_fit_depth_dB']=depth(t.fit_dBsm)
                    x[c+'_five_range_dB']=t.five_range_dB
                    x[c+'_center_range_dB']=b[c+'_four_range_dB']
                x['depth_dB']=x.C_depth_dB
                x['depth_bin']=10*(x.depth_dB//10).astype(int)
                x['change_dB']=x.C_dBsm-x.A_dBsm
                x['clear']=abs(x.change_dB)>.5
                for label,key in [('ordinary_','plain'),('fit_','w1')]:
                    compare(x,label,x[label+'A_dBsm'],x[label+'C_dBsm'])
                    check(x[label+'change_dB'],ref[key][tag+'_change_dB'])
                x['control_step_dB']=x.fit_change_dB-x.ordinary_change_dB
                x['control_sign_flip']=x.fit_change_dB*x.ordinary_change_dB<0.
                if variant=='plain':plain=x.copy()
                for label in ['ordinary_','fit_']:gains(x,label,plain)
                x['trial_step_dB']=x.change_dB-plain.change_dB
                x['both_right']=x.ordinary_right&x.fit_right
                x['both_pass']=~(x.ordinary_over3|x.fit_over3)
                x['both_miss']=x.ordinary_over3&x.fit_over3
                v.append(x)
    return pd.concat(v,ignore_index=True)

def selections(x):
    yield 'all',x
    for flag in MASK:yield flag,x[x[flag]]

def counts(x,by):
    rows=[]
    agg={'n':('az_deg','size')}
    for p in ['ordinary_','fit_']:
        for col in ['right','over3','over_half','level_pass','pass_wrong','pass_miss',
                    'gain','loss','sign_gain','sign_loss','weak']:
            agg[p+col]=(p+col,'sum')
        for stat in ['max','median']:agg[p+stat+'_dB']=(p+'abs_dB',stat)
    for col in ['clear','control_sign_flip','both_right','both_pass','both_miss']:agg[col]=(col,'sum')
    for sel,v in selections(x):
        t=v.groupby(GROUP+by,sort=False).agg(**agg).reset_index()
        rows.append(t.assign(selection=sel))
    t=pd.concat(rows,ignore_index=True)
    for p in ['ordinary_','fit_']:
        a=t[t.variant=='plain'].reset_index(drop=True)
        b=t[t.variant=='W1'].reset_index(drop=True)
        equal(a[['tag','method','selection']+by],b[['tag','method','selection']+by])
        equal(b[p+'over3'],a[p+'over3']-b[p+'gain']+b[p+'loss'])
        equal(b[p+'right'],a[p+'right']+b[p+'sign_gain']-b[p+'sign_loss'])
    return t

def sensitivity(x,b):
    """Keep A and C, the four numerical controls and all paired combinations separate."""
    center=x[x.tag=='center']
    rows=[]
    for (k,var),v in center.groupby(['method','variant'],sort=False):
        v=v.reset_index(drop=True)
        t=v[KEY+['region','method','variant','depth_dB','depth_bin','change_dB']+MASK].copy()
        matrix=[]
        for ra in REF:
            for rc in REF:
                h=b[rc+'_C_dBsm']-b[ra+'_A_dBsm']
                matrix.append(h)
                if ra==rc:
                    t[ra+'_change_dB']=h
                    t[ra+'_error_dB']=v.change_dB-h
                    t[ra+'_over3']=abs(v.change_dB-h)>3.
                    t[ra+'_right']=h*v.change_dB>0.
        m=np.stack(matrix)
        d=v.change_dB.to_numpy()
        lo=m.min(0)
        hi=m.max(0)
        check(lo,b.four_low_dB)
        check(hi,b.four_high_dB)
        check(t.F871_error_dB,v.ordinary_error_dB)
        check(t.fit16_error_dB,v.fit_error_dB)
        t['min_ref_dB']=lo
        t['max_ref_dB']=hi
        t['max_abs_dB']=abs(m-d).max(0)
        t['right_count']=(m*d>0).sum(0)
        t['miss_count']=(abs(m-d)>3.).sum(0)
        t['all16_pass']=t.miss_count==0
        t['all16_right']=t.right_count==16
        t['all16_clear']=((lo>.5)&(d>.5))|((hi<-.5)&(d<-.5))
        equal(t.all16_pass,(d-lo<=3.)&(hi-d<=3.))
        equal(t.all16_right,(lo*d>0)&(hi*d>0))
        rows.append(t)
    data=pd.concat(rows,ignore_index=True)
    agg={k+'_'+m:(k+'_'+m,'sum') for k in REF for m in ['right','over3']}
    agg.update(n=('az_deg','size'),all16_right=('all16_right','sum'),all16_pass=('all16_pass','sum'),
               all16_clear=('all16_clear','sum'),worst_dB=('max_abs_dB','max'))
    out=[v.groupby(['method','variant'],sort=False).agg(**agg).reset_index().assign(selection=sel)
         for sel,v in selections(data)]
    return data,pd.concat(out,ignore_index=True)

def frequency(x):
    """Rows are matched on the same angle, basis and fit at all three frequencies."""
    out=[]
    for (k,var),q in x.groupby(['method','variant'],sort=False):
        tables={f:g.reset_index(drop=True) for f,g in q.groupby('tag',sort=False)}
        b=tables['center']
        t=b[KEY+MASK+['region','method','variant','depth_dB','depth_bin']].copy()
        for f,y in tables.items():
            equal(y[KEY+MASK],b[KEY+MASK])
            for key in ['change_dB','ordinary_change_dB','fit_change_dB','ordinary_error_dB','fit_error_dB']:
                t[f+'_'+key]=y[key]
        d=np.stack([tables[f].change_dB for f in FREQ])
        t['trial_range_dB']=np.ptp(d,axis=0)
        t['same_clear']=(d.min(0)>.5)|(d.max(0)<-.5)
        t['flip']=(d.min(0)<=0)&(d.max(0)>=0)
        for label in ['ordinary','fit']:
            r=np.stack([tables[f][label+'_change_dB'] for f in FREQ])
            t[label+'_range_dB']=np.ptp(r,axis=0)
            t[label+'_right']=(r*d>0).all(0)
            t[label+'_pass']=(abs(d-r)<=3).all(0)
            t[label+'_right_and_pass']=t[label+'_right']&t[label+'_pass']
            t[label+'_max_dB']=abs(d-r).max(0)
        t['both_right_and_pass']=t.ordinary_right_and_pass&t.fit_right_and_pass
        out.append(t)
    d=pd.concat(out,ignore_index=True)
    keys='same_clear flip ordinary_right ordinary_pass ordinary_right_and_pass fit_right fit_pass fit_right_and_pass both_right_and_pass'.split()
    agg={k:(k,'sum') for k in keys}
    agg.update(n=('az_deg','size'),median_range_dB=('trial_range_dB','median'),max_range_dB=('trial_range_dB','max'))
    counts=[v.groupby(['method','variant'],sort=False).agg(**agg).reset_index().assign(selection=sel)
            for sel,v in selections(d)]
    return d,pd.concat(counts,ignore_index=True)
