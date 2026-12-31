"""Construct paired controls and trial levels directly from the solved amplitudes."""
from pathlib import Path
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
KEY=['az_deg','el_deg','pol']
BASES=['T12','G12']
FITS=['plain','W1','strong']
CASES=['D','S','O','K']
REF=['b','a','fit_b','fit_a']
WIDTHS=[0,10,30]
MASK=['eligible','fit_eligible','four_eligible','four_stable','cross','four_cross']
PAIRKEY=['case','width_deg']
TRIALKEY=PAIRKEY+['method','variant']
TOL=.5
LIMIT=3.

def close(a,b):np.testing.assert_allclose(a,b,rtol=0,atol=1.e-9)
def equal(a,b):np.testing.assert_array_equal(a,b)

def template(width):
    return pd.DataFrame(dict(az_deg=np.repeat(np.arange(0,360,5),6),
        el_deg=np.tile(np.repeat([-60,0,60],2),72),pol=np.tile(['VV','HH'],216),
        GHz=5.,width_deg=width,region=np.tile(['oblique']*2+['broadside']*2+['oblique']*2,72)))

def repeat(x):
    assert x.size==108
    return np.tile(x.reshape(18,3,2),(4,1,1))

def average(q,width):
    """Periodic trapezoidal integration on power, centered on the given look."""
    assert q.shape==(72,3,2) and not np.iscomplexobj(q)
    if not width:return q
    step=width//10
    assert step in [1,3] and 10*step==width
    z=.5*(np.roll(q,step,axis=0)+np.roll(q,-step,axis=0))
    z+=sum(np.roll(q,k,axis=0) for k in range(1-step,step))
    z/=2*step
    # Independent sliding windows. Check both the wrap and the full mean.
    idx=(np.arange(72)[:,None]+np.arange(-step,step+1))%72
    p=q[idx]
    np.testing.assert_allclose(z,.5*(p[:,:-1]+p[:,1:]).mean(1),rtol=1.e-12,atol=0.)
    np.testing.assert_allclose(z.mean(0),q.mean(0),rtol=1.e-12,atol=0.)
    return z

def db(q,width):
    assert q.shape==(72,3,2) and np.isfinite(q).all()
    equal(q,np.tile(q[:18],(4,1,1)))
    x=4*np.pi*average(abs(q)**2,width)
    assert x.min()>0.
    return 10*np.log10(x).ravel()

def depth(x):
    q=np.asarray(x).reshape(72,3,2)
    return (q.max(0)-q).ravel()

def selected(q):
    yield 'all',q
    for name in MASK:yield name,q[q[name]]

def read(root):
    amp={};trial={}
    for c in CASES:
        m={}
        for g in ['a','b']:
            with np.load(root/'R2'/(c+'5'+g+'.npz')) as ctrl:
                assert ctrl['case']==c and ctrl['MHz']==5000.
                equal(ctrl['variants'][[0,2,3]],[[0,0],[1,1],[1,10]])
                equal(ctrl['az'],np.arange(0,360,5))
                equal(ctrl['el'],[-60,0,60])
                m[g]=int(ctrl['panels'])
                for label,i in [('',0),('fit_',2),('strong_',3)]:
                    amp[c,label+g]=ctrl['amp'][i]
                amp[c,'bare_'+g]=repeat(ctrl['bare'])
                if c!='D':close(amp[c,'bare_'+g],amp['D','bare_'+g])
        assert m['a']<m['b']
        with np.load(root/('R4' if c=='D' else 'R5')/(c+'5.npz')) as a:
            assert a['case']==c and a['GHz']==5.
            equal(a['labels'],BASES)
            equal(a['variants'],FITS)
            for k in BASES:
                u=a[k+'_amp']
                assert u.shape==(3,108)
                for i,v in enumerate(FITS):trial[c,k,v]=repeat(u[i])
    return amp,trial

def coarse_fine(amp,c,width):
    """Check total, bare and total-minus-bare, using relative complex L2 for averages."""
    def parts(g):
        h=amp[c,g];n=amp[c,'bare_'+g]
        return [h,n,h-n]
    good=np.ones(432,bool)
    for a,b in zip(parts('a'),parts('b')):
        err=average(abs(a-b)**2,width)/average(abs(a)**2,width)
        good&=(abs(db(a,width)-db(b,width))<=TOL)
        good&=(np.sqrt(err).ravel()<=1.-10.**(-TOL/20))
    return good

def controls(amp,width):
    levels={c:{k:db(amp[c,k],width) for k in REF+['strong_b','strong_a']} for c in CASES}
    valid={c:coarse_fine(amp,c,width) for c in CASES}
    rows=[]
    for c in CASES[1:]:
        q=template(width);q['case']=c
        u=levels['D'];v=levels[c]
        for k in u:
            q[k+'_D_dBsm']=u[k];q[k+'_X_dBsm']=v[k]
            q[k+'_change_dB']=v[k]-u[k]
        def stack(cols):return np.stack(cols)
        def interval(names):
            values=stack([v[j]-u[i] for i in names for j in names])
            return values.min(0),values.max(0)
        def clear(pair):
            lo,hi=pair
            return (lo>TOL)|(hi<-TOL)
        def qualifies(i,j):
            lo,hi=v[i]-u[i],v[j]-u[j]
            return (abs(u[i]-u[j])<=TOL)&(abs(v[i]-v[j])<=TOL)&(lo*hi>0)&(abs(lo)>TOL)&(abs(hi)>TOL)
        q['eligible']=qualifies('a','b')
        q['fit_eligible']=qualifies('fit_a','fit_b')
        q['cross']=q.eligible&clear(interval(['a','b']))&valid[c]&valid['D']
        q['four_eligible']=q.eligible&q.fit_eligible&(q.b_change_dB*q.fit_b_change_dB>0)
        q['four_cross']=q.four_eligible&q.cross&clear(interval(REF))
        q['ref_min_dB'],q['ref_max_dB']=interval(REF)
        q['ref_signal']=clear(interval(REF))
        q['ref_same_sign']=(q.ref_min_dB>0)|(q.ref_max_dB<0)
        for name,x in [('D',u),('X',v)]:
            q[name+'_ref_range_dB']=np.ptp(stack([x[k] for k in REF]),axis=0)
            q[name+'_depth_dB']=depth(x['b'])
        q['four_stable']=q.four_eligible&(q.D_ref_range_dB<=TOL)&(q.X_ref_range_dB<=TOL)
        q['depth_bin']=10*(q.X_depth_dB//10).astype(int)
        q['size_bin']=pd.cut(abs(q.b_change_dB),[-1,.1,.25,.5,1.,2.,3.,np.inf],
                  labels=['0-.1','.1-.25','.25-.5','.5-1','1-2','2-3','>3']).astype(str)
        q['trial_pair']=c+' minus D'
        rows.append(q)
    return levels,rows

def check_raw(root,q):
    """Compare independently recovered unaveraged masks and levels with R2."""
    b=pd.read_csv(root/'R2/paired.csv.gz')
    assert len(b)==3*432
    keys=['case']+KEY
    b=b.set_index(keys).sort_index()
    x=q[q.width_deg==0].set_index(keys).sort_index()
    assert x.index.is_unique
    equal(x.index.to_numpy(),b.index.to_numpy())
    equal(x[MASK],b[MASK])
    for k in REF:
        for suffix in ['D_dBsm','X_dBsm','change_dB']:
            h=k+'_'+suffix
            close(b[h],x[h])

def load(folder):
    amp,trial=read(folder.parent)
    refs=[];controls_by_width={};trials={}
    for width in WIDTHS:
        levels,rows=controls(amp,width)
        controls_by_width[width]=levels
        refs.extend(rows)
        for key,q in trial.items():trials[(width,)+key]=db(q,width)
    q=pd.concat(refs,ignore_index=True)
    check_raw(folder.parent,q)
    return q,controls_by_width,trials

def shared_cost(root):
    """Each vehicle is solved once. Count probe assembly inside the build."""
    rows=[]
    for c in CASES:
        with np.load(root/('R4' if c=='D' else 'R5')/(c+'5.npz')) as z:
            q=dict(case=c,GHz=5.,build_cpu_s=z['cpu_s'].item(),build_elapsed_s=z['wall_s'].item(),
                   probe_cpu_s=z['cost'][0],probe_elapsed_s=z['cost'][1],
                   sweep_cpu_s=z['sweep'][0],sweep_elapsed_s=z['sweep'][1],
                   peak_MiB=max(z['peak_MiB'].item(),z['sweep'][2]))
            q['cpu_s']=q['build_cpu_s']+q['sweep_cpu_s']
            q['elapsed_s']=q['build_elapsed_s']+q['sweep_elapsed_s']
            for k in BASES:
                times=z[k+'_timing'].sum(1)
                q[k+'_setup_s']=z[k+'_setup'][:,0].sum()
                for i,v in enumerate(FITS):
                    q[k+'_'+v+'_s']=times[i,0]
                q[k+'_qr_s']=z[k+'_qr'][5] if k+'_qr' in z else 0.
            assert q['cpu_s']>q['build_cpu_s']>q['probe_cpu_s']>0
            rows.append(q)
    return pd.DataFrame(rows)
