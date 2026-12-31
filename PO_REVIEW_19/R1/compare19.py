"""Per-look signed levels, mesh steps, complex differences and junction fluxes."""
from archive19 import *
PAIRS={'F871_to_S24':('F871','S24'),'F871_to_Q192':('F871','Q192'),'S24_to_Q192':('S24','Q192')}
def angles():
    a=rows()
    a['GHz']=10.
    a['region']=np.where(a.el_deg==0,'broadside','oblique')
    return a
def complex_step(q,u,v):
    for key,value in [('first',u),('second',v),('difference',v-u)]:
        q[key+'_real_m']=value.real.ravel()
        q[key+'_imag_m']=value.imag.ravel()
    q['difference_mm']=1.e3*abs(v-u).ravel()
    q['phase_deg']=np.angle(v/u,deg=True).ravel()
    q['relative']=abs(v/u-1).ravel()
def flags(x):
    for name,limit in [('half',.5),('3',3.)]:
        x['over_'+name]=x.signed_dB.abs()>limit
        x['gain_'+name]=(x.baseline_dB.abs()>limit)&~x['over_'+name]
        x['loss_'+name]=(x.baseline_dB.abs()<=limit)&x['over_'+name]

def level(c,test,field,name,u,v,before,first,second):
    q=angles()
    q['case']=c;q['test']=test;q['field']=field;q['method']=name
    q['first_dBsm']=db(u).ravel();q['second_dBsm']=db(v).ravel()
    q['signed_dB']=q.second_dBsm-q.first_dBsm
    q['baseline_dB']=before.ravel()
    q['first_spread_dB']=np.ptp(db(first['amp']),axis=0).ravel()
    q['second_spread_dB']=np.ptp(db(second['amp']),axis=0).ravel()
    q['first_depth_dB']=(db(u).max(0)-db(u)).ravel()
    q['second_depth_dB']=(db(v).max(0)-db(v)).ravel()
    q['bin_dB']=10*(q.first_depth_dB//10).astype(int)
    complex_step(q,u,v)
    flags(q)
    return q

def levels(data):
    records=[]
    for c,g in data.items():
        for test,(a,b) in PAIRS.items():
            x,y=g[a],g[b]
            u,v=x['amp'],y['amp']
            ordinary=db(v[0])-db(u[0])
            for k,name in CHOICES.items():
                records.append(level(c,test,'total',name,u[k],v[k],ordinary,x,y))
            records.append(level(c,test,'total','W1_second_only',u[0],v[2],ordinary,x,y))
            i,j=tile(x['bare']),tile(y['bare'])
            for label,f,h in [('bare',i,j),('increment',u[0]-i,v[0]-j)]:
                records.append(level(c,test,label,'plain',f,h,db(h)-db(f),x,y))
        for a,x in g.items():
            u=x['amp']
            for k,name in CHOICES.items():
                if k:records.append(level(c,a+'_fit','total',name,u[0],u[k],np.zeros_like(abs(u[0])),x,x))
    d=pd.concat(records,ignore_index=True)
    assert len(d)==2*432*(3*8+3*4)
    err=d.signed_dB-(db(d.second_real_m+1j*d.second_imag_m)-db(d.first_real_m+1j*d.first_imag_m))
    assert abs(err).max()<1.e-10
    for (_,t),a in d[(d.method=='plain')].groupby(['case','test']):
        def vector(field):
            x=a[a.field==field]
            return (x.difference_real_m+1j*x.difference_imag_m).to_numpy()
        np.testing.assert_allclose(vector('total'),vector('bare')+vector('increment'),atol=1.e-14,rtol=0)
    return d

def flux(data,projected,d):
    records=[]
    for c,g in projected.items():
        for test,(a,b) in PAIRS.items():
            for k,name in CHOICES.items():
                x=g[a][k];y=g[b][k]
                t=d[(d.case==c)&(d.test==test)&(d.field=='total')&(d.method==name)].copy()
                for tag,v in [('first',x),('second',y),('difference',y-x)]:
                    t[tag+'_norm']=tile(np.linalg.norm(v,axis=0)).ravel()
                t['relative_flux']=t.difference_norm/t.first_norm
                t['large_flux']=t.relative_flux>.1
                t['quiet_flux']=t.large_flux&~t.over_half
                rows=[]
                for grid in [a,b]:
                    z=data[c][grid]
                    rows.append({key:tile(z[key][k]).ravel() for key in ['inner','held','fin','near','far','surface']})
                for key in rows[0]:
                    t['first_'+key]=rows[0][key]
                    t['second_'+key]=rows[1][key]
                records.append(t)
    return pd.concat(records,ignore_index=True)

def level_counts(d,by):
    flags={k:(k,'sum') for k in ['over_half','over_3','gain_half','loss_half','gain_3','loss_3']}
    maximum=lambda x:x.abs().max()
    return d.groupby(['case','test','field','method']+by,sort=False).agg(n=('pol','size'),**flags,
       max_dB=('signed_dB',maximum),median_dB=('signed_dB',lambda x:x.abs().median()),
       max_mm=('difference_mm','max'),max_phase_deg=('phase_deg',maximum),
       median_relative=('relative','median'),max_relative=('relative','max')).reset_index()

def current_counts(d):
    rms=lambda x:np.sqrt(np.mean(x*x))
    extra={k:(k,rms) for k in d if k.split('_')[-1] in ['inner','held','fin','near','far','surface']}
    return d.groupby(['case','test','method'],sort=False).agg(n=('pol','size'),large=('large_flux','sum'),
        quiet=('quiet_flux','sum'),median=('relative_flux','median'),max=('relative_flux','max'),**extra).reset_index()

def screens(data):
    """Use old numerical ranges only to flag today's mesh change."""
    out=[]
    for c,g in data.items():
        F,S,Q=(z['amp'] for z in [g['F871'],g['S24'],g['Q192']])
        four=db(np.stack([F[0],S[0],F[2],S[2]]))
        six=np.concatenate([four,db(Q[[0,2]])])
        for k in (0,2):
            q=angles()
            q['case']=c
            q['method']=CHOICES[k]
            u,v=db(F[k]),db(Q[k])
            q['first_dBsm']=u.ravel()
            q['second_dBsm']=v.ravel()
            q['signed_dB']=(v-u).ravel()
            q['first_depth_dB']=(u.max(0)-u).ravel()
            q['second_depth_dB']=(v.max(0)-v).ravel()
            q['bin_dB']=10*(q.first_depth_dB//10).astype(int)
            q['four_low_dBsm']=four.min(0).ravel()
            q['four_high_dBsm']=four.max(0).ravel()
            q['six_low_dBsm']=six.min(0).ravel()
            q['six_high_dBsm']=six.max(0).ravel()
            q['six_range_dB']=np.ptp(six,axis=0).ravel()
            q['outside_old_range_dB']=np.maximum(four.min(0)-v,np.maximum(0.,v-four.max(0))).ravel()
            for label,flag in [('span',abs(db(S[k])-u)),('four',np.ptp(four,axis=0)),
                               ('five',np.ptp(db(F),axis=0))]:
                for limit in (.5,3.):
                    x=q.copy()
                    x['test']=label
                    x['limit_dB']=limit
                    x['range_dB']=flag.ravel()
                    x['alarm']=x.range_dB>limit
                    x['moved']=x.signed_dB.abs()>limit
                    x['hit']=x.moved&x.alarm
                    x['false_alarm']=~x.moved&x.alarm
                    x['miss']=x.moved&~x.alarm
                    x['clear']=~x.moved&~x.alarm
                    out.append(x)
    return pd.concat(out,ignore_index=True)

def screen_counts(d,by):
    v=d.groupby(['case','method','test','limit_dB']+by,sort=False).agg(
        n=('pol','size'),moved=('moved','sum'),hits=('hit','sum'),misses=('miss','sum'),
        false_alarms=('false_alarm','sum'),clear=('clear','sum'),
        max_outside_dB=('outside_old_range_dB','max'),max_six_dB=('six_range_dB','max')).reset_index()
    assert (v.hits+v.misses==v.moved).all()
    assert (v.moved+v.false_alarms+v.clear==v.n).all()
    return v

def components(data):
    """Leave one term fixed to expose interference in the ordinary return."""
    out=[]
    for case,g in data.items():
        first,second=g['F871'],g['Q192']
        u,v=[tile(t['bare']) for t in (first,second)]
        x,y=[t['amp'][0] for t in (first,second)]
        dh,di=v-u,(y-v)-(x-u)
        np.testing.assert_allclose(x+dh+di,y,rtol=0,atol=1.e-14)
        for name,z in [('bare_only',x+dh),('increment_only',x+di)]:
            q=level(case,'F871_to_Q192',name,'plain',x,z,db(y)-db(x),first,second)
            # The full mesh step is the baseline. The two provisional levels
            # change one term each. Only their complex changes are additive.
            q['full_dBsm']=db(y).ravel()
            q['full_depth_dB']=(db(y).max(0)-db(y)).ravel()
            q['bare_step_mm']=1.e3*abs(dh).ravel()
            q['increment_step_mm']=1.e3*abs(di).ravel()
            q['combined_step_mm']=1.e3*abs(y-x).ravel()
            q['mutual_angle_deg']=np.angle(di/dh,deg=True).ravel()
            q['opposed']=q.mutual_angle_deg.abs()>90.
            q['bare_larger']=q.bare_step_mm>q.increment_step_mm
            out.append(q)
    return pd.concat(out,ignore_index=True)
