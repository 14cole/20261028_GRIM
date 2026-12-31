"""Audit each archived result and compute all signed changes in physical coordinates."""
from solve17 import HERE,ROOT,R15,FREQ,model,patch
import sys
import numpy as np
import pandas as pd
import fields
from fields import db,rows,save,tile
R16=ROOT/'PO_REVIEW_16'
sys.path.insert(0,str(R16/'R1'))
import traces

JOBS=['low','mid','high']
PAIR={'down':('mid','low'),'up':('mid','high'),'across':('low','high'),
      'prior28':('center','offset'),'order':('mid','center')}
CHOICES={0:'plain',1:'w0.1',2:'w1',3:'w10',4:'half'}
PARTS={'inner':slice(0,144),'held':slice(144,237),'fin':slice(237,255)}

def relative(x,y):return np.linalg.norm(x-y)/np.linalg.norm(y)

def load():
    tests=[];costs=[];data={}
    for tag in JOBS:
        with patch.dict(model.sets,{tag:('A',FREQ[tag],(2,4,6),16)}):
            data[tag]=fields.audit(HERE,tag,tests,costs)
        z=data[tag]
        assert z['left_E'].shape==(2,4,255,108) and np.isfinite(z['left_E']).all()
        # Complex residuals are in the frames rotating with the four arms.
        for i,j in enumerate((0,2)):
            for sub,t in PARTS.items():
                reconstructed=np.sqrt(np.mean(abs(z['left_E'][i,:,t])**2,axis=(0,1)))
                np.testing.assert_allclose(reconstructed,z[sub][j].ravel(),rtol=5.e-12,atol=1.e-14)
    old=fields.archive(R15/'R5','standard')
    ordinary=dict(np.load(ROOT/'PO_REVIEW_12/R2/n56.npz'))
    replay=fields.replay(data['mid'],ordinary)
    for name in ['amp','bare','roots','inner','held','fin','surface','current']:
        x,y=data['mid'][name],old[name]
        replay['replay_'+name]=relative(x,y)
        assert replay['replay_'+name]<2.e-7
    for tag in ('center','offset'):
        data[tag]=fields.audit(R15/'R2',tag,tests,costs)
        np.testing.assert_array_equal(data[tag]['rule'],(3,4,6))
    for tag,z in data.items():
        np.testing.assert_array_equal(z['loc'],old['loc'])
        np.testing.assert_array_equal(z['root_ids'],old['root_ids'])
        assert z['panels']==87840 and z['unknowns']==175584 and z['span_cells']==16
        assert float(z['disk'])==8283622288
    for key in ('low','high'):
        np.testing.assert_allclose(abs(data[key]['MHz']-10000.),.1,atol=5.e-12,rtol=0)
    # Retain the previous center solution as the source of all center comparisons.
    old['left_E']=data['mid']['left_E']
    data['mid']=old
    return data,pd.concat(tests,ignore_index=True),pd.DataFrame(costs),pd.DataFrame([replay])

def signed(z,ref,trial,test,kind,i,j,x,y,plain,span):
    a=z[ref];b=z[trial]
    d=fields.table(x,y,span)
    d['test']=test;d['field']=kind;d['method']=CHOICES[j]
    d['first']=ref;d['second']=trial
    d['first_MHz']=float(a['MHz']);d['second_MHz']=float(b['MHz'])
    d['first_method']=CHOICES[i]
    d['first_real_m']=x.real.ravel();d['first_imag_m']=x.imag.ravel()
    d['second_real_m']=y.real.ravel();d['second_imag_m']=y.imag.ravel()
    d['delta_mm']=1000*abs(y-x).ravel()
    d['baseline_dB']=plain.ravel()
    for label,lim in (('3',3.),('half',.5)):
        d['gain_'+label]=(d.baseline_dB.abs()>lim)&(d.abs_dB<=lim)
        d['loss_'+label]=(d.baseline_dB.abs()<=lim)&(d.abs_dB>lim)
    d['first_fit_spread_dB']=np.ptp(db(a['amp']),axis=0).ravel()
    d['second_fit_spread_dB']=np.ptp(db(b['amp']),axis=0).ravel()
    d['region']=np.where(d.el_deg==0,'broadside','oblique')
    return d

def compare(z):
    _,_,span=fields.control()
    r=[]
    for test,(ref,trial) in PAIR.items():
        a=z[ref];b=z[trial]
        plain=db(b['amp'][0])-db(a['amp'][0])
        for j in CHOICES:
            r.append(signed(z,ref,trial,test,'total',j,j,a['amp'][j],b['amp'][j],plain,span))
        for kind in ['bare','increment']:
            def part(t):
                h=tile(t['bare'])
                return h if kind=='bare' else t['amp'][0]-h
            x,y=part(a),part(b)
            r.append(signed(z,ref,trial,test,kind,0,0,x,y,db(y)-db(x),span))
        # Hold the ordinary first-frequency comparator fixed, even for the fit.
        r.append(signed(z,ref,trial,test+'_fixed','total',0,2,a['amp'][0],b['amp'][2],plain,span))
    for tag,a in z.items():
        for j in [1,2,3,4]:
            r.append(signed(z,tag,tag,'fit_'+tag,'total',0,j,a['amp'][0],a['amp'][j],
                            np.zeros_like(span),span))
    out=pd.concat(r,ignore_index=True)
    assert np.isfinite(out.select_dtypes(include=np.number)).all().all()
    return out.rename(columns={'control_range_dB':'center_eight_range_dB'})

def summarize(t,by):
    return t.groupby(['test','field','method']+by,sort=False).agg(
        n=('az_deg','size'),over3=('over3','sum'),over_half=('over_half','sum'),
        gain3=('gain_3','sum'),loss3=('loss_3','sum'),gain_half=('gain_half','sum'),loss_half=('loss_half','sum'),
        max_dB=('abs_dB','max'),median_dB=('abs_dB','median'),
        max_phase_deg=('phase_deg',lambda x:x.abs().max()),max_mm=('delta_mm','max'),
        median_mm=('delta_mm','median'),max_complex_relative=('relative','max')).reset_index()

def sectors(X):
    V=np.fft.fft(X,axis=0)/2
    energy=(abs(V)**2).sum(axis=1)
    total=(abs(X)**2).sum(axis=(0,1))
    np.testing.assert_allclose(energy.sum(0),total,rtol=1.e-12,atol=1.e-20)
    return energy,total

def roots(z):
    detail=[];summary=[]
    for test,(ref,trial) in PAIR.items():
        for i,label in CHOICES.items():
            a=z[ref]['roots'][i];b=z[trial]['roots'][i]
            energy,total=sectors(b-a)
            r=np.sqrt(total)/np.linalg.norm(a,axis=(0,1))
            d=rows();d['test']=test;d['method']=label
            d['first_MHz']=float(z[ref]['MHz']);d['second_MHz']=float(z[trial]['MHz'])
            d['relative']=tile(r).ravel();d['over10']=d.relative>.1
            d['delta_norm']=tile(np.sqrt(total)).ravel()
            for k in range(4):d[f'sector{k}']=tile(energy[k]/total).ravel()
            detail.append(d)
            summary.append(dict(test=test,method=label,n=len(d),over10=d.over10.sum(),median=d.relative.median(),
                       max_step=d.relative.max(),all_relative=np.linalg.norm(b-a)/np.linalg.norm(a),
                       **{f'sector{k}':energy[k].sum()/total.sum() for k in range(4)}))
    return pd.concat(detail,ignore_index=True),pd.DataFrame(summary)

def probes(z):
    out=[];details=[]
    for tag in JOBS:
        a=z[tag]
        for i,label in enumerate(('plain','w1')):
            for key,s in PARTS.items():
                v=a['left_E'][i,:,s]
                qt,total=sectors(v)
                d=rows();d['run']=tag;d['method']=label;d['partition']=key
                d['MHz']=float(a['MHz'])
                d['rms']=tile(np.sqrt(total/(4*v.shape[1]))).ravel()
                np.testing.assert_allclose(d.rms,tile(a[key][2*i]).ravel(),rtol=1.e-9,atol=1.e-11)
                for k in range(4):d[f'sector{k}_rms']=tile(np.sqrt(qt[k]/(4*v.shape[1]))).ravel()
                details.append(d)
                p=dict(run=tag,method=label,partition=key,MHz=float(a['MHz']),sites=4*v.shape[1]//3,
                       mean_rms=d.rms.mean(),max_rms=d.rms.max(),rms_total=np.sqrt(np.mean(abs(v)**2)))
                for k in range(4):
                    p[f'sector{k}_fraction']=qt[k].sum()/total.sum()
                    p[f'sector{k}_rms']=np.sqrt(qt[k].sum()/v.size)
                out.append(p)
    return pd.concat(details,ignore_index=True),pd.DataFrame(out)

def decomposition(x,e,train,fixed=None):
    """Fit one spatial pattern on 54 distinct columns, then freeze it."""
    U,s,Vh=np.linalg.svd(x[:,train],full_matrices=False)
    u=U[:,0] if fixed is None else fixed
    assert abs(np.linalg.norm(u)-1)<1.e-9
    q=u.conj()@x
    g=q**2
    alt=abs(q)**2
    def scalar(g):return np.vdot(g[train],e[train])/np.vdot(g[train],g[train])
    approx=scalar(g)*g
    power=scalar(alt)*alt
    out=dict(leading_fraction=s[0]**2/(s@s),alignment=abs(np.vdot(U[:,0],u)))
    for tag,sel in [('fit',train),('held',~train)]:
        out[tag+'_root']=relative(u[:,None]*q[sel],x[:,sel])
        out[tag+'_field']=relative(approx[sel],e[sel])
        out[tag+'_power']=relative(power[sel],e[sel])
    d=rows().iloc[:108].copy()
    d['fit']=train
    d['change_real_m']=e.real;d['change_imag_m']=e.imag
    d['mode_real_m']=approx.real;d['mode_imag_m']=approx.imag
    d['root_residual']=np.linalg.norm(x-u[:,None]*q,axis=0)/np.linalg.norm(x,axis=0)
    d['field_residual_mm']=1000*abs(e-approx)
    return out,d,u

def pattern(z):
    mid=z['mid']
    xyz=traces.quadlines(model.vehicle('standard'),mid['root_ids'])
    # Quarter-turn decomposition is evaluated on actual root edges before any averaging.
    train=rows().az_deg.to_numpy()[:108]%10==0
    assert train.sum()==54
    out=[];detail=[]
    with np.load(R16/'R1/currents.npz') as a,np.load(R16/'R6/higher.npz') as b:
        np.testing.assert_array_equal(a['root_xyz'],b['root_xyz'])
        d=(b['T8_root']-a['T8_root']).reshape(168,108)
        e=(b['T8_amp']-a['T8_amp'])[:18].ravel()
        tri=a['root_xyz']
    for bins in [2,18]:
        W=traces.maps(xyz,'A',False,bins,False)
        T=traces.maps(tri,'A',False,bins,True)
        desc,rec,fixed=decomposition(T@d,e,train)
        out.append(dict(test='T8',method='base_to_higher',bins=bins,locked=False,**desc))
        detail.append(rec.assign(test='T8',method='base_to_higher',bins=bins,locked=False))
        for test,(ref,trial) in PAIR.items():
            for j,label in [(0,'plain'),(2,'w1')]:
                x=W@(z[trial]['roots'][j]-z[ref]['roots'][j]).reshape(264,108)
                h=(z[trial]['amp'][j]-z[ref]['amp'][j])[:18].ravel()
                for locked in (False,True):
                    desc,rec,u=decomposition(x,h,train,fixed if locked else None)
                    out.append(dict(test=test,method=label,bins=bins,locked=locked,**desc))
                    detail.append(rec.assign(test=test,method=label,bins=bins,locked=locked))
    full=pd.concat(detail,ignore_index=True)
    assert np.isfinite(full.select_dtypes(include=np.number)).all().all()
    return full,pd.DataFrame(out)

def probe_steps(z):
    """Compare sibling responses of complex interior residual and root traces."""
    train=rows().az_deg.to_numpy()[:108]%10==0
    result=[];diagnostics=[]
    for test in ('down','up','across'):
        ref,trial=PAIR[test]
        for v,i in enumerate((0,2)):
            x=z[trial]['roots'][i]-z[ref]['roots'][i]
            X=np.fft.fft(x,axis=0)/2
            for part,s in PARTS.items():
                a=z[ref]['left_E'][v,:,s];b=z[trial]['left_E'][v,:,s]
                y=b-a
                Y=np.fft.fft(y,axis=0)/2
                np.testing.assert_allclose(np.linalg.norm(y),np.linalg.norm(Y),atol=1.e-11)
                for sector in ['all','0','1','2','3']:
                    if sector=='all':
                        r=x.reshape(-1,108)
                        h=y.reshape(-1,108)
                    else:
                        r=X[int(sector)]
                        h=Y[int(sector)]
                    u,sv,_=np.linalg.svd(r[:,train],full_matrices=False)
                    q=u[:,0].conj()@r
                    fit=h[:,train]@q[train].conj()/np.vdot(q[train],q[train])
                    pred=fit[:,None]*q
                    # The physical RMS divisor includes the four arms, even on one sector.
                    divisor=np.sqrt(y.shape[0]*y.shape[1])
                    s0=dict(test=test,method=CHOICES[i],partition=part,sector=sector)
                    rnorm=np.linalg.norm(r);hnorm=np.linalg.norm(h)
                    result.append(dict(**s0,root_fraction=(rnorm/np.linalg.norm(x))**2,
                        probe_fraction=(hnorm/np.linalg.norm(y))**2,
                        rms_change=hnorm/(divisor*np.sqrt(108)),
                        train_fraction=sv[0]**2/(sv@sv),
                        held_root=relative(u[:,0,None]*q[~train],r[:,~train]),
                        held_probe=relative(pred[:,~train],h[:,~train]),
                        held_probe_residual=np.linalg.norm((pred-h)[:,~train])/(divisor*np.sqrt(54))))
                    d=rows().iloc[:108].copy().assign(**s0)
                    d['fit']=train
                    d['rms_change']=np.linalg.norm(h,axis=0)/divisor
                    d['rms_residual']=np.linalg.norm(pred-h,axis=0)/divisor
                    diagnostics.append(d)
    return pd.concat(diagnostics,ignore_index=True),pd.DataFrame(result)

def midpoint(z):
    """Symmetric complex differences. Straight-line motion has no even part."""
    collected=[]
    rows0=rows().iloc[:108]
    cuts={'all':np.ones(108,bool),'broadside':rows0.el_deg.to_numpy()==0,
          'oblique':rows0.el_deg.to_numpy()!=0}
    def record(X,part,method,sector='all',scale=1.):
        # X has one row per frequency and one last-axis column per independent look.
        assert X.shape[0]==3 and X.shape[-1]==108
        for name,sel in cuts.items():
            low,center,high=X[...,sel]
            odd=(high-low)/2
            even=(high+low)/2-center
            step=np.linalg.norm(odd)
            bend=np.linalg.norm(even)
            half_sq=(np.linalg.norm(high-center)**2+np.linalg.norm(low-center)**2)/2
            np.testing.assert_allclose(step**2+bend**2,half_sq,atol=1.e-25,rtol=1.e-9)
            rms=scale/np.sqrt(center.size)
            collected.append(dict(field=part,method=method,sector=sector,region=name,
                columns=int(sel.sum()),center_rms=np.linalg.norm(center)*rms,odd_rms=step*rms,
                even_rms=bend*rms,even_over_odd=bend/step))
    bare=np.stack([z[tag]['bare'].reshape(-1) for tag in JOBS])
    record(bare,'bare','plain')
    for p,i in enumerate((0,2)):
        label=CHOICES[i]
        a=np.stack([z[tag]['amp'][i,:18].reshape(-1) for tag in JOBS])
        record(a,'total',label)
        if i==0:record(a-bare,'increment',label)
        fields={'root':np.stack([z[tag]['roots'][i] for tag in JOBS])}
        for part,s in PARTS.items():
            fields[part]=np.stack([z[tag]['left_E'][p,:,s] for tag in JOBS])
        for part,values in fields.items():
            record(values,part,label)
            for j in range(4):
                # Divide by two once more to give the RMS per physical component on all four arms.
                record(np.fft.fft(values,axis=1)[:,j]/2,part,label,str(j),.5)
    return pd.DataFrame(collected)

def parts(d):
    """Cross-check the ordinary complex-field identity before taking absolute values."""
    records=[]
    for test in PAIR:
        m=d[(d.test==test)&(d.method=='plain')]
        r=rows()
        r['test']=test
        for part in ('total','bare','increment'):
            x=m[m.field==part].reset_index(drop=True)
            np.testing.assert_array_equal(x[['az_deg','el_deg','pol']].to_numpy(),rows().to_numpy())
            u=x.first_real_m.to_numpy()+1j*x.first_imag_m.to_numpy()
            v=x.second_real_m.to_numpy()+1j*x.second_imag_m.to_numpy()
            if part=='total':total=v-u
            if part=='bare':bare=v-u
            if part=='increment':inc=v-u
            r['step_'+part+'_mm']=1.e3*abs(v-u)
        np.testing.assert_allclose(total,bare+inc,rtol=1.e-12,atol=1.e-15)
        r['residual_fraction']=abs(total)/(abs(bare)+abs(inc))
        r['phase_between_deg']=np.angle(inc/bare,deg=True)
        assert r.residual_fraction.max()<=1.+1.e-11
        records.append(r)
    return pd.concat(records,ignore_index=True)
