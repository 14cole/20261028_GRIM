"""Check complete smooth and polygonal fields, their changes, and order attribution."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
R11=ROOT/'PO_REVIEW_11'
R12=ROOT/'PO_REVIEW_12'
R1=HERE.parent/'R1'
R2=HERE.parent/'R2'
R7=HERE.parent/'R7'
AZ=np.arange(0,360,5)
EL=np.array([-60,0,60])
CUT=np.meshgrid(AZ,EL,['VV','HH'],indexing='ij')
F=(10000.,10000.028)
TAGS=['Q346','C12','E12']

def db(z):return 10*np.log10(4*np.pi*abs(z)**2)
def phase(y,x):return np.angle(y/x,deg=True)
def flat(x):return np.asarray(x).ravel()
def tile(v):return np.tile(v,(72,1,1)) if v.ndim==2 else np.tile(v,(4,1,1))

def read(path):
    with np.load(path) as z:return {k:z[k] for k in z.files}

def study():
    q0=read(R12/'R9/346.npz')
    q1=read(HERE/'wall.npz')
    c=read(R11/'R2/cfie_10_12.npz')
    e=read(R11/'R2/efie_10_12.npz')
    g=read(HERE/'smooth.npz')
    h=read(R7/'peak.npz')
    assert q1['MHz']==g['MHz']==h['MHz']==F[1]
    assert q0['GHz']==c['GHz']==e['GHz']==10
    assert q1['panels']==83616 and q1['unknowns']==167136
    assert q1['meridian']==871 and q1['M']==96 and q1['drive_order']==4
    for name in ['coordinates','indices','rule','drive_order','az','el','M','meridian','panels','unknowns','disk_bytes']:
        np.testing.assert_array_equal(q0[name],q1[name])
    np.testing.assert_array_equal(q1['rule'],[3,4,6])
    np.testing.assert_array_equal(q1['az'],AZ)
    for z in (q1,g,h,c,e):np.testing.assert_array_equal(z['el'],EL)
    for z in (c,e):
        np.testing.assert_array_equal(z['points'],g['nodes'])
        assert z['intervals']==1019 and z['converged'] and z['increments'].shape==(34,3,2)
        np.testing.assert_allclose(z['amp'],tile(z['increments'].sum(0)),atol=1.e-13,rtol=1.e-10)
    np.testing.assert_array_equal(g['methods'],['C12','E12'])
    np.testing.assert_array_equal(h['method'],['C12','E12','M16'])
    assert g['orders'].shape==(2,35,3,2) and g['diag'].shape==(2,35,2)
    assert np.isfinite(g['diag']).all() and g['diag'][:,:,1].max()<1.e-9
    np.testing.assert_allclose(g['orders'].sum(1),g['amp'],atol=1.e-13)
    raw=np.empty((2,3,49,72,3,2),complex)
    raw.fill(0.)
    audits=[]
    pair_controls=[]
    timings=[]
    for j,(freq,q) in enumerate(zip(F,[q0,q1])):
        np.testing.assert_allclose(q['bare'],tile(q['orders'].sum(0)),atol=1.e-13)
        np.testing.assert_allclose(q['bare'],np.roll(q['bare'],3,axis=0),rtol=0,atol=1.e-10)
        assert q['diag'].shape==(49,2) and q['diag'][:,1].max()<1.e-9
        raw[j,0]=np.tile(q['orders'],(1,4,1,1))
        direct=read((R1 if not j else R7)/f'p346_{freq:.10g}.npz')
        assert direct['MHz']==freq and direct['diag'][1]<1.e-9
        np.testing.assert_array_equal(direct['order'],q['rule'])
        if j:
            az=read(R7/'azimuth.npz')
            assert az['MHz']==freq
            np.testing.assert_allclose(az['q346'][0],direct['amp'][0],atol=1.e-10)
            np.testing.assert_allclose(q['current'][6,0],direct['current'][0],rtol=1.e-6,atol=1.e-11)
            replay=az['q346']
            smooth_pairs=h['amp']
            smooth=g['orders']
        else:
            replay=direct['amp']
            terms=[]
            for tag in ['C12','E12','M16']:
                z=read(R2/(tag+'.npz'))
                k=np.flatnonzero(z['MHz']==freq).item()
                terms.append(z['amp'][k])
            smooth_pairs=np.stack(terms)
            smooth=np.stack([c['increments'],e['increments']])
        assert replay.shape==(72,3,2)
        np.testing.assert_allclose(raw[j,0,6],replay,atol=2.e-9,rtol=1.e-7)
        np.testing.assert_allclose(q['diag'][6,0],direct['diag'][0],rtol=1.e-5)
        np.testing.assert_allclose(smooth[:,6],smooth_pairs[:2],atol=1.e-8,rtol=1.e-7)
        pair_controls.append(smooth_pairs)
        for i,tag in enumerate(['C12','E12']):
            raw[j,i+1,:smooth.shape[1]]=np.broadcast_to(smooth[i,:,None],(smooth.shape[1],72,3,2))
            s=[c,e][i] if not j else g
            cond=s['condition_by_mode'][6] if not j else g['diag'][i,6,0]
            audits.append(dict(MHz=freq,grid=tag,max_order=smooth.shape[1]-1,cond6=cond,
                peak_pair_diff_m=abs(smooth[i,6]-smooth_pairs[i]).max(),
                max_residual=s['residual'].item() if not j else g['diag'][i,:,1].max(),
                last_m=abs(smooth[i,-1]).max(),last_dB=abs(db(smooth[i].sum(0))-db(smooth[i,:-1].sum(0))).max()))
        audits.append(dict(MHz=freq,grid='Q346',max_order=48,cond6=q['diag'][6,0],
                peak_pair_diff_m=abs(raw[j,0,6]-replay).max(),
                direct0_diff_m=abs(raw[j,0,6,0]-direct['amp'][0]).max(),
                max_residual=q['diag'][:,1].max(),last_m=np.nan,last_dB=np.nan))
        for name,s,gb in [('Q346',q,q['disk_bytes'].item()/1.e9)]+(
                [('C12 and E12',g,g['spill_gb'].item())] if j else [('C12',c,np.nan),('E12',e,np.nan)]):
            timings.append(dict(MHz=freq,solve=name,**{k:s[k].item() for k in ['cpu_s','wall_s','peak_MiB']},scratch_GB=gb))
    assert np.isfinite(raw).all()
    return raw,np.stack(pair_controls),pd.DataFrame(audits),pd.DataFrame(timings)

def frame():
    return pd.DataFrame(dict(az_deg=flat(CUT[0]),el_deg=flat(CUT[1]),pol=flat(CUT[2])))

def levels(f,kind,y,spread,magnetic=None):
    # Each component uses its own reference depth, shared by all methods.
    d=frame()
    d['MHz']=f
    d['component']=kind
    b=y[1]
    d['smooth_range_dB']=flat(spread)
    d['depth_dB']=flat(db(b).max((0,1))-db(b))
    d['depth_bin']=10*(d.depth_dB//10)
    for tag,t in zip(TAGS,y):
        d[tag+'_real_m']=flat(t.real);d[tag+'_imag_m']=flat(t.imag)
        d[tag+'_dBsm']=flat(db(t))
        d[tag+'_dB']=flat(db(t)-db(b))
        d[tag+'_phase_deg']=flat(phase(t,b))
        d[tag+'_mm']=flat(abs(t-b)*1000)
        d[tag+'_miss']=abs(d[tag+'_dB'])>3
    d['vs_E12_dB']=flat(db(y[0])-db(y[2]))
    d['miss_both']=d.Q346_miss&(abs(d.vs_E12_dB)>3)
    if magnetic is not None:
        d['M16_dBsm']=flat(db(magnetic))
        d['M16_dB']=flat(db(magnetic)-db(b))
        d['M16_phase_deg']=flat(phase(magnetic,b))
        d['vs_M16_dB']=flat(db(y[0])-db(magnetic))
    return d

def decompose(total,pair):
    rest=total-pair
    d=frame()
    d['total_mm']=flat(1000*abs(total))
    d['pair_mm']=flat(1000*abs(pair))
    d['rest_mm']=flat(1000*abs(rest))
    d['rest_ratio']=flat(abs(rest)/abs(total))
    d['pair_projection']=flat((pair*total.conj()).real/abs(total)**2)
    d['other_projection']=flat((rest*total.conj()).real/abs(total)**2)
    d['pair_share']=flat(abs(pair)/(abs(pair)+abs(rest)))
    np.testing.assert_allclose(d.pair_projection+d.other_projection,1.,atol=1.e-9)
    return d

def tables(raw,controls):
    sums=raw.sum(2)
    pairs=raw[:,:,6]
    rows=[];projection=[];per_order=[]
    for i,f in enumerate(F):
        total=sums[i]
        pair=pairs[i]
        for k,z in [('total',total),('pair',pair),('remaining',total-pair)]:
            span=np.ptp(db(z[1:]),axis=0)
            if k=='pair':span=tile(np.ptp(db(controls[i]),axis=0))
            rows.append(levels(f,k,z,span,tile(controls[i,2]) if k=='pair' else None))
        for iref,refname in [(1,'C12'),(2,'E12')]:
            p=decompose(total[0]-total[iref],pair[0]-pair[iref])
            p['MHz']=f
            p['contrast']='Q346_minus_'+refname
            projection.append(p)
        for m,v in enumerate(raw[i].transpose(1,0,2,3,4)):
            for j,e in enumerate(EL):
                for k,pol in enumerate(['VV','HH']):
                    y=v[:,0,j,k]
                    per_order.append(dict(MHz=f,el_deg=e,pol=pol,m=m,
                        Q346_real_m=y[0].real,Q346_imag_m=y[0].imag,
                        C12_real_m=y[1].real,C12_imag_m=y[1].imag,
                        E12_real_m=y[2].real,E12_imag_m=y[2].imag,
                        Q346_error_mm=1.e3*abs(y[0]-y[1]),smooth_diff_mm=1.e3*abs(y[2]-y[1])))
    delta=sums[1]-sums[0]
    delta6=pairs[1]-pairs[0]
    for name,i in [('Q346',0),('C12',1),('E12',2),('error',None)]:
        t=delta[i] if i is not None else delta[0]-delta[1]
        u=delta6[i] if i is not None else delta6[0]-delta6[1]
        p=decompose(t,u)
        p['MHz']=F[1]
        p['contrast']=name+'_step'
        projection.append(p)
    changes=[]
    for k,z in [('total',sums),('pair',pairs),('remaining',sums-pairs)]:
        d=frame()
        d['component']=k
        d['from_MHz'],d['to_MHz']=F
        d['depth_dB']=flat(db(z[0,1]).max((0,1))-db(z[0,1]))
        d['depth_bin']=10*(d.depth_dB//10)
        for i,tag in enumerate(TAGS):
            x,y=z[:,i]
            d[tag+'_before_dBsm']=flat(db(x))
            d[tag+'_after_dBsm']=flat(db(y))
            d[tag+'_dB']=flat(db(y)-db(x))
            d[tag+'_phase_deg']=flat(phase(y,x))
            d[tag+'_mm']=flat(1000*abs(y-x))
        prior=flat(abs(db(z[0,0])-db(z[0,1]))>3)
        after=flat(abs(db(z[1,0])-db(z[1,1]))>3)
        d['gained']=prior&~after
        d['lost']=~prior&after
        changes.append(d)
    return pd.concat(rows,ignore_index=True),pd.concat(changes,ignore_index=True),pd.concat(projection,ignore_index=True),pd.DataFrame(per_order)

def angular_steps(raw):
    # Differences of the complete complex fields, checked against the sum
    # of the individual differences through the unpaired Nyquist order.
    jump=raw[1]-raw[0]
    np.testing.assert_allclose(jump.sum(1),raw[1].sum(1)-raw[0].sum(1),atol=1.e-12)
    out=[]
    for i,name in enumerate(TAGS):
        for j,el in enumerate(EL):
            for k,pol in enumerate(['VV','HH']):
                step=jump[i,:,0,j,k]
                norm=abs(step)
                for m,value in enumerate(step):
                    out.append(dict(method=name,el_deg=el,pol=pol,order=m,
                        real_mm=1.e3*value.real,imag_mm=1.e3*value.imag,change_mm=1.e3*abs(value),
                        share=abs(value)/norm.sum(),leader=m==norm.argmax()))
    return pd.DataFrame(out)

def pooled(p):
    out=[]
    for (frequency,name,broad),x in p.groupby(['MHz','contrast',p.el_deg==0]):
        def rms(v):
            return np.sqrt(np.mean(v**2))
        total=rms(x.total_mm)
        out.append(dict(MHz=frequency,contrast=name,region='broadside' if broad else 'oblique',
            n=len(x),total_rms_mm=total,pair_rms_mm=rms(x.pair_mm),rest_rms_mm=rms(x.rest_mm),
            rest_ratio=rms(x.rest_mm)/total,projection=np.average(x.pair_projection,weights=x.total_mm**2)))
    return pd.DataFrame(out)

def summary(t,by):
    out=[]
    for key,x in t.groupby(by):
        out.append(dict(zip(by,key),n=len(x),over_three=x.Q346_miss.sum(),miss_both=x.miss_both.sum(),
            over_half=(abs(x.Q346_dB)>.5).sum(),max_dB=abs(x.Q346_dB).max(),
            max_phase_deg=abs(x.Q346_phase_deg).max(),smooth_max_dB=x.smooth_range_dB.max()))
    return pd.DataFrame(out)

def save(name,t,draw):
    file=HERE/name
    if draw:t.to_csv(file,index=False)
    pd.testing.assert_frame_equal(pd.read_csv(file),t,check_dtype=False,rtol=1.e-8,atol=1.e-10)

def run(draw):
    raw,controls,audit,timing=study()
    t,change,p,order=tables(raw,controls)
    for name,d in [('levels.csv.gz',t),('cuts.csv',t.query('az_deg==0').reset_index(drop=True)),
            ('depth.csv',summary(t,['MHz','component','depth_bin'])),('summary.csv',summary(t,['MHz','component'])),
            ('changes.csv.gz',change),('steps.csv',change.query('az_deg==0').reset_index(drop=True)),
            ('pooled.csv',pooled(p)),('projection.csv.gz',p),('attribution.csv',p.query('az_deg==0').reset_index(drop=True)),
            ('orders.csv',order),('angular_steps.csv',angular_steps(raw)),('audit.csv',audit),('timing.csv',timing)]:
        save(name,d,draw)
    if draw:
        from charts import plot
        plot(t,order,HERE)
        print(summary(t,['MHz','component']).round(6).to_string(index=False))
    print('Verified complete polygonal and smooth fields, projected order 6, 2,592 levels and 1,296 paired changes.')
if __name__=='__main__':run('generate' in sys.argv[1:])
