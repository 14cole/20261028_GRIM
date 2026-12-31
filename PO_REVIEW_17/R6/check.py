"""Numerical replay, frequency steps and sector diagnostics on the original taper."""
from pathlib import Path
import sys
from scipy.spatial.distance import cdist
P=Path(__file__).resolve().parent
R16=P.parents[1]/'PO_REVIEW_16'
sys.path.insert(0,str(R16/'R1'))
from results import *
from current17 import TAGS,TRIALS
METHODS=['T8','T8c','T12','L12','G12']
OFF=['low','high']

def read_all():
    out={}
    for tag,f in TAGS.items():
        name='mid' if tag=='center' else tag
        z=dict(np.load(P/(tag+'.npz')))
        with np.load(P.parent/'R3'/(name+'.npz')) as r:
            assert abs(r['MHz']-1000*f)<1.e-9
            z.update(plain=r['amp'][0],fit=r['amp'][2],plain_root=r['roots'][0].reshape(264,108),
                fit_root=r['roots'][2].reshape(264,108))
            z['quad_ids']=r['root_ids']
        assert z['what']==tag and z['GHz']==f
        assert z['labels'].tolist()==METHODS and z['diag'].shape==(5,4,3)
        assert z['stats'][0,0]==z['stats'][1,0]==11040
        assert z['stats'][:,1:4].max()<1.e-9 and z['diag'][:,:,1:].max()<1.e-8
        sub=z.copy()
        for k in ['stats','diag','labels']:sub[k]=sub[k][2:]
        audit(sub,'A',False,['12'])
        out[tag]=z
    return out

def replay_and_frames(a):
    rows=[]
    with np.load(R16/'R6/higher.npz') as prev:
        for tag,z in a.items():
            for k in ['root','root_xyz','ed','mask','sides','points','ratio','N']:
                np.testing.assert_array_equal(prev[k],z[k])
            np.testing.assert_array_equal(a['center']['quad_ids'],z['quad_ids'])
        for lab in METHODS:
            row={'method':lab}
            for k in ['amp','root']:
                y=a['center'][lab+'_'+k]
                x=prev[lab+'_'+k]
                row[k+'_relative']=np.linalg.norm(x-y)/np.linalg.norm(x)
                row[k+'_max']=peak(x-y)
                assert row[k+'_relative']<1.e-6
            rows.append(row)
    xyz=a['center']['root_xyz'].mean(1)
    dist=cdist(xyz@np.array([[0,1,0],[-1,0,0],[0,0,1]]),xyz)
    h=dist.argmin(1)
    assert len(set(h))==168 and np.max(np.min(dist,axis=1))<1.e-12
    perm=np.stack([np.arange(168),h,h[h],h[h[h]]])
    np.testing.assert_array_equal(h[perm[-1]],perm[0])
    for z in a.values():
        for lab in METHODS:
            root=z[lab+'_root'].reshape(168,108)
            zeroth=root[perm].mean(0)
            assert np.linalg.norm(zeroth-z[lab+'_root0'])<1.e-9*np.linalg.norm(root)
            comp=z[lab+'_component']
            assert comp.shape==(4,108)
            field=comp.sum(0).reshape(18,3,2)+z['fixed']
            np.testing.assert_allclose(z[lab+'_amp'],np.tile(field,(4,1,1)),atol=1.e-11,rtol=0)
            assert np.isfinite(field).all() and np.isfinite(root).all()
    return pd.DataFrame(rows),perm

def frozen():
    # Fit on one half of the earlier integration data, before looking at
    # either of the new frequencies.
    mask=base().az_deg.to_numpy()[:108]%10==0
    with np.load(R16/'R6/higher.npz') as y,np.load(R16/'R1/currents.npz') as x:
        X=(y['T8_root']-x['T8_root']).reshape(168,108)
        E=(y['T8_amp']-x['T8_amp'])[:18].ravel()
    u=np.linalg.svd(X[:,mask],full_matrices=False)[0][:,0]
    return u,mask

def ratio(u,v):return np.linalg.norm(u)/np.linalg.norm(v)

def score_pattern(X,E,u,train):
    # Fit a scalar on alternating azimuths, and test on the other azimuths.
    q=u.conj()@X
    g=q*q
    coef=np.vdot(g[train],E[train])/np.vdot(g[train],g[train])
    pred=coef*g
    mag=np.vdot(abs(g[train]),E[train])/np.vdot(abs(g[train]),abs(g[train]))
    d={}
    for name,i in [('train',train),('test',~train)]:
        d[name+'_n']=int(i.sum())
        d[name+'_root']=ratio(X[:,i]-u[:,None]*q[i],X[:,i])
        d[name+'_square']=ratio(E[i]-pred[i],E[i])
        d[name+'_magnitude']=ratio(E[i]-mag*abs(g[i]),E[i])
    return d,pred

def singular(z,k,tag,u):
    def get(name):return z[k+'_sv_'+name]
    r=get('vector')
    assert np.isfinite(r).all() and get('singular')>0 and get('gap')>=1.
    assert get('transpose')<1.e-8
    return dict(tag=tag,GHz=TAGS[tag],method=k,sigma=float(get('singular')),gap=float(get('gap')),
         iterations=int(get('iterations')),inverse_fit=float(get('fit')),residual=max(get('resid')),
         alignment=abs(np.vdot(u,r))/np.linalg.norm(r),root_ratio=float(get('root_fraction')),
         symmetry=float(get('transpose')),condition=z['diag'][METHODS.index(k),0,0])

def full_spectrum(tag,z):
    rows=[]
    with np.load(P/(tag+'_spectrum.npz')) as file:
        assert file['GHz']==z['GHz']
        cpu,wall,mem=file['cost']
        for k in (['T8','T8c','T12'] if tag=='center' else ['T8']):
            v=file[k]
            assert np.all(np.diff(v)<=0) and v[-1]>0
            assert v.size*4==z['stats'][METHODS.index(k),0]
            err=abs(z[k+'_sv_singular']/v[-1]-1.)
            gap=v[-2]/v[-1]
            rows.append(dict(tag=tag,GHz=z['GHz'],method=k,n=len(v),largest=v[0],second=v[-2],smallest=v[-1],
                ratio=v[0]/v[-1],gap=gap,sigma_error=err,gap_error=abs(z[k+'_sv_gap']/gap-1.),
                total_cpu_s=cpu,total_elapsed_s=wall,peak_MiB=mem))
    return rows

def mode_response(z,k):
    return z[k+'_sv_vector'][:,None]*z[k+'_sv_coeff'],z[k+'_sv_field']

def freqstep(a,tag,k,u,train):
    x,y=a['center'],a[tag]
    if k in ['plain','fit']:
        d=observed(y[k],x[k])
        d['root_rel']=repeat(relative(y[k+'_root'],x[k+'_root']))
        d['method']=k;d['GHz']=TAGS[tag];d['tag']=tag
        return d
    A=x[k+'_amp'];B=y[k+'_amp']
    X=x[k+'_root'].reshape(168,108);Y=y[k+'_root'].reshape(168,108)
    W=Y-X
    E=(B-A)[:18].ravel()
    d=observed(B,A)
    d['tag']=tag;d['GHz']=TAGS[tag];d['method']=k
    d['root_rel']=repeat(relative(Y,X))
    d['mm']=1000*abs(B-A).ravel()
    d['reference_step_dB']=(db(y['plain'])-db(x['plain'])).ravel()
    d['fit_step_dB']=(db(y['fit'])-db(x['fit'])).ravel()
    d['step_error_dB']=d.delta_dB-d.reference_step_dB
    d['fit_error_dB']=d.delta_dB-d.fit_step_dB
    d['error_over3']=d.step_error_dB.abs()>3
    d['fit_error_over3']=d.fit_error_dB.abs()>3
    d['first_error_dB']=(db(A)-db(x['plain'])).ravel()
    d['second_error_dB']=(db(B)-db(y['plain'])).ravel()
    d['gain']=(abs(d.first_error_dB)>3)&(abs(d.second_error_dB)<=3)
    d['loss']=(abs(d.first_error_dB)<=3)&(abs(d.second_error_dB)>3)
    z=y[k+'_root0']-x[k+'_root0']
    e=y[k+'_component'][0]-x[k+'_component'][0]
    d['invariant_root_share']=repeat((norm(z)/norm(W))**2)
    d['invariant_mm']=repeat(1000*abs(e))
    d['other_mm']=repeat(1000*abs(E-e))
    # Scalar amplitudes include all four band sectors and the fixed ends.
    f,pred=score_pattern(W,E,u,train)
    f.update(tag=tag,method=k,root0=ratio(z,W)**2,without_zero=ratio(E-e,E),zero_field=ratio(e,E))
    v,s,_=np.linalg.svd(W[:,train],full_matrices=False)
    fitted=v[:,0]
    t,_=score_pattern(W,E,fitted,train)
    f.update(svd_fraction=s[0]**2/(s@s),svd_alignment=abs(np.vdot(u,fitted)),
        local_root=t['test_root'],local_square=t['test_square'])
    h=d[KEY+['tag','GHz','method']].iloc[:108].copy()
    h['train']=train
    for name,w in [('observed',E),('square',pred),('invariant',e)]:
        h[name+'_real_m']=w.real;h[name+'_imag_m']=w.imag
    mode=None
    if k in ['T8','T8c','T12']:
        rx,ex=mode_response(x,k);ry,ey=mode_response(y,k)
        dy=ey-ex
        mode=dict(tag=tag,method=k,root_residual=ratio(W-(ry-rx),W),field_residual=ratio(E-dy,E),
             zero_root_residual=ratio(z-(ry-rx),z),zero_field_residual=ratio(e-dy,e),
             root_alignment=abs(np.vdot(x[k+'_sv_vector'],y[k+'_sv_vector']))/
             (np.linalg.norm(x[k+'_sv_vector'])*np.linalg.norm(y[k+'_sv_vector'])))
        h['singular_real_m']=dy.real;h['singular_imag_m']=dy.imag
    return d,f,h,mode

def level_data(z,tag):
    q=[]
    for k in METHODS:
        d=observed(z[k+'_amp'],z['plain'])
        d['tag']=tag;d['GHz']=TAGS[tag];d['method']=k
        d['fit_dBsm']=db(z['fit']).ravel()
        d['fit_dB']=d.level_dBsm-d.fit_dBsm
        d['fit_miss']=abs(d.fit_dB)>3
        d['range_dB']=abs(d.ref_dBsm-d.fit_dBsm)
        d['close']=d.range_dB<=.5
        d['both_miss']=d.over3&d.fit_miss
        d['both_pass']=~d.over3&~d.fit_miss
        d['close_miss']=d.over3&d.close
        q.append(d)
    return pd.concat(q,ignore_index=True)

def main(make):
    from triplet_test import verify
    verify()
    a=read_all()
    first,perm=replay_and_frames(a)
    u,train=frozen()
    levels=[];changes=[];summary=[];sing=[];modes=[];complex_steps=[];controls=[];times=[]
    for tag,z in a.items():
        levels.append(level_data(z,tag))
        t=costs(z,tag)
        t['GHz']=TAGS[tag]
        t['sv_cpu_s']=z['diagnostic_cost'][:,0]
        t['sv_elapsed_s']=z['diagnostic_cost'][:,1]
        t['raw_cpu_s']=z['raw'][0]
        times.append(t)
        for k in METHODS:
            if k.startswith('T'):sing.append(singular(z,k,tag,u))
            if tag=='center':continue
            d,f,h,m=freqstep(a,tag,k,u,train)
            changes.append(d);summary.append(f);complex_steps.append(h)
            if m is not None:modes.append(m)
        if tag!='center':
            for k in ['plain','fit']:controls.append(freqstep(a,tag,k,u,train))
    d=pd.concat(levels,ignore_index=True)
    s=pd.concat(changes,ignore_index=True)
    c=pd.concat(complex_steps,ignore_index=True)
    m=c[c.method.str.startswith('T')].copy()
    c=c.drop(columns=['singular_real_m','singular_imag_m'])
    files={'spectrum.csv':pd.DataFrame([r for tag,z in a.items() for r in full_spectrum(tag,z)]),
        'replay.csv':first,'timing.csv':pd.concat(times,ignore_index=True),'singular.csv':pd.DataFrame(sing),
        'pattern.csv':pd.DataFrame(summary),'modes.csv':pd.DataFrame(modes),'complex.csv.gz':c,'triplet.csv.gz':m,
        'levels.csv.gz':d,'changes.csv.gz':s,'controls.csv.gz':pd.concat(controls,ignore_index=True)}
    from screen import screen
    files.update(screen(d,R16))
    for name,v in [('level',d),('step',s)]:
        agg=dict(n=('az_deg','size'),over_half=('over_half','sum'),over3=('over3','sum'),
             median_dB=('abs_dB','median'),max_dB=('abs_dB','max'))
        if name=='step':
            agg.update(root_median=('root_rel','median'),max_mm=('mm','max'),median_mm=('mm','median'))
            keys='error_over3 fit_error_over3 gain loss'.split()
        else:keys='close close_miss fit_miss both_miss both_pass'.split()
        for key in keys:agg[key]=(key,'sum')
        for suffix,by in [('',[]),('_cuts',['el_deg','pol']),('_depth',['bin_dB'])]:
            files[name+suffix+'.csv']=v.groupby(['tag','method']+by,sort=False).agg(**agg).reset_index()
    for name,v in files.items():
        assert not v.isna().any().any(),name
        save(P,name,v,make)
    if make:
        from plotfreq import draw
        draw(P,d,s,c)
    print('Verified 15 coupled solutions, the 10 GHz replay,',len(d),'levels and',len(s),'paired frequency changes.')
if __name__=='__main__':main(sys.argv[1:]==['generate'])
