"""Every look, every 10 dB depth bin and all interior prescriptions."""
from controls18 import *

PAIRS={'down':('center','low'),'up':('center','high'),'across':('low','high'),
       'span':('center','S24')}
FREQUENCIES=('low','center','high')

def signed(c,first,second,field,i,j,test,u,v,before):
    m=c[first]
    n=c[second]
    q=fields.table(u,v,np.ptp(db(m['amp']),axis=0))
    q.rename(columns={'control_range_dB':'first_spread_dB'},inplace=True)
    q['test']=test;q['method']=CHOICES[j];q['first_method']=CHOICES[i]
    q['first']=first;q['second']=second;q['field']=field
    q['first_GHz']=float(m['MHz']/1000.);q['GHz']=float(n['MHz']/1000.)
    q['region']=np.where(q.el_deg==0,'broadside','oblique')
    q['second_spread_dB']=np.ptp(db(n['amp']),axis=0).ravel()
    for name,z in [('first',u),('second',v)]:
        q[name+'_real_m']=z.real.ravel()
        q[name+'_imag_m']=z.imag.ravel()
    q['step_mm']=(1.e3*abs(v-u)).ravel()
    q['ordinary_dB']=before.ravel()
    for label,value in [('half',.5),('3',3.)]:
        q['gain_'+label]=(abs(q.ordinary_dB)>value)&(q.abs_dB<=value)
        q['loss_'+label]=(abs(q.ordinary_dB)<=value)&(q.abs_dB>value)
    return q

def trials(c):
    comparisons=[]
    for test,(first,second) in PAIRS.items():
        a=c[first]['amp'];b=c[second]['amp']
        plain=db(b[0])-db(a[0])
        for i in CHOICES:
            comparisons.append(signed(c,first,second,'total',i,i,test,a[i],b[i],plain))
        comparisons.append(signed(c,first,second,'total',0,2,test+'_fixed',a[0],b[2],plain))
        x=tile(c[first]['bare']);y=tile(c[second]['bare'])
        for label,u,v in [('bare',x,y),('increment',a[0]-x,b[0]-y)]:
            comparisons.append(signed(c,first,second,label,0,0,test,u,v,db(v)-db(u)))
    for tag in TAGS:
        a=c[tag]['amp']
        for i in [1,2,3,4]:
            comparisons.append(signed(c,tag,tag,'total',0,i,'fit_'+tag,a[0],a[i],np.zeros_like(db(a[0]))))
    d=pd.concat(comparisons,ignore_index=True)
    assert len(d)==432*(8*len(PAIRS)+4*len(TAGS))
    # Verify the paired sign and complex component closure independently.
    for method in CHOICES.values():
        levels=d[(d.method==method)&(d.field=='total')]
        def diff(k):return levels[levels.test==k].signed_dB.to_numpy()
        np.testing.assert_allclose(diff('across'),diff('up')-diff('down'),atol=1.e-11,rtol=0.)
    for test in PAIRS:
        t=d[(d.test==test)&(d.method=='plain')]
        def delta(field):
            s=t[t.field==field]
            return (s.second_real_m-s.first_real_m).to_numpy()+1j*(s.second_imag_m-s.first_imag_m).to_numpy()
        np.testing.assert_allclose(delta('total'),delta('bare')+delta('increment'),atol=1.e-14,rtol=1.e-12)
    return d

def counts(t,keys):
    return t.groupby(['test','method','field']+keys,sort=False).agg(
        n=('az_deg','size'),over3=('over3','sum'),over_half=('over_half','sum'),
        gain_3=('gain_3','sum'),loss_3=('loss_3','sum'),
        gain_half=('gain_half','sum'),loss_half=('loss_half','sum'),
        max_dB=('abs_dB','max'),median_dB=('abs_dB','median'),max_mm=('step_mm','max'),
        median_mm=('step_mm','median'),max_phase_deg=('phase_deg',lambda y:y.abs().max())).reset_index()

def residuals(t,keys):
    return t.groupby(['run','method']+keys,sort=False).agg(
        n=('az_deg','size'),fit=('inner','mean'),body=('held','mean'),fin=('fin','mean'),
        body_max=('held','max'),fin_max=('fin','max'),surface=('surface','mean'),
        median_root=('root_change_rel','median'),max_root=('root_change_rel','max'),
        body_worse=('held_worse','sum'),fin_worse=('fin_worse','sum')).reset_index()

def flux(c,d):
    # Signed 264-vector changes. All span grids have matching physical endpoints.
    records=[];sums=[]
    for test,(first,second) in PAIRS.items():
        for i,name in CHOICES.items():
            r0=c[first]['roots'][i]
            r1=c[second]['roots'][i]
            delta=r1-r0
            power=(abs(np.fft.fft(delta,axis=0)/2)**2).sum(axis=1)
            sq=np.sum(abs(delta)**2,axis=(0,1))
            np.testing.assert_allclose(power.sum(0),sq,atol=1.e-22,rtol=1.e-12)
            q=d[(d.method==name)&(d.test==test)&(d.field=='total')].copy()
            q['root_step']=tile(np.sqrt(sq)/np.linalg.norm(r0,axis=(0,1))).ravel()
            q['over10']=q.root_step>.1
            q['silent']=q.over10&~q.over_half
            for j in range(4):q['sector'+str(j)]=tile(power[j]/sq).ravel()
            records.append(q)
            sums.append(dict(test=test,method=name,n=len(q),over10=q.over10.sum(),
                   silent=q.silent.sum(),median=q.root_step.median(),peak=q.root_step.max(),
                   relative=relative(r1,r0),
                   **{'sector'+str(j):power[j].sum()/sq.sum() for j in range(4)}))
    return pd.concat(records,ignore_index=True),pd.DataFrame(sums)

def inside(c):
    data=[];aggregate=[];steps=[]
    for tag in TAGS:
        for j,label in enumerate(('plain','w1')):
            for part,columns in SECTIONS.items():
                z=c[tag]['left_E'][j,:,columns]
                q=rows();q['run']=tag;q['method']=label;q['part']=part
                q['GHz']=FREQ[tag]/1000.
                q['rms']=tile(np.sqrt(np.mean(abs(z)**2,axis=(0,1)))).ravel()
                f=np.fft.fft(z,axis=0)/2
                rq=[]
                r=dict(run=tag,method=label,part=part,sites=4*z.shape[1]//3,
                       mean_per_look=q.rms.mean(),global_rms=np.sqrt(np.mean(abs(z)**2)))
                for m,w in enumerate(f):
                    key='sector'+str(m)
                    val=np.sqrt(np.mean(abs(w)**2,axis=0))/2
                    rq.append(val**2)
                    q[key]=tile(val).ravel()
                    r[key]=np.sqrt(np.mean(val**2))
                np.testing.assert_allclose(np.sqrt(sum(rq)),q.rms.values[:108],rtol=1.e-12)
                data.append(q);aggregate.append(r)
    for test,(first,second) in PAIRS.items():
        for j,label in enumerate(('plain','w1')):
            for part,columns in SECTIONS.items():
                v=c[first]['left_E'][j,:,columns]
                w=c[second]['left_E'][j,:,columns]
                modes=np.fft.fft(w-v,axis=0)/2
                rms=np.sqrt(np.mean(abs(w-v)**2))
                steps.append(dict(test=test,method=label,part=part,rms=rms,relative=relative(w,v),
                                **{'sector'+str(m):np.sqrt(np.mean(abs(y)**2))/2 for m,y in enumerate(modes)}))
    return pd.concat(data,ignore_index=True),pd.DataFrame(aggregate),pd.DataFrame(steps)

def span_screen(q):
    # Which of trial frequency/fit spread and actual span-grid sensitivity
    # agree on the same F871 level at the center? Use pre-existing .5 dB cut.
    rows0=[];counts=[]
    for method in ['plain','w1']:
        x=q[(q.method==method)&(q.field=='total')]
        def sub(test):return x[x.test==test].reset_index(drop=True)
        s=sub('span')
        s['low_dBsm']=sub('down').level_dBsm
        s['high_dBsm']=sub('up').level_dBsm
        s['freq_span_dB']=np.ptp(s[['low_dBsm','ref_dBsm','high_dBsm']].values,axis=1)
        s['five_span_dB']=s.first_spread_dB
        s['weight_step_dB']=q[(q.test=='fit_center')&(q.method=='w1')].abs_dB.to_numpy()
        for k in ['freq_span_dB','five_span_dB','weight_step_dB']:
            flag=s[k]>.5
            s[k+'_flag']=flag
            for cutoff,label in [(.5,'over_half'),(3.,'over3')]:
                target=s[label]
                counts.append(dict(method=method,measure=k,cutoff=cutoff,n=len(s),misses=target.sum(),
                    flag=flag.sum(),hits=(flag&target).sum(),false_alarm=(flag&~target).sum(),
                    missed=(~flag&target).sum(),quiet=(~flag&~target).sum()))
        rows0.append(s)
    return pd.concat(rows0,ignore_index=True),pd.DataFrame(counts)
