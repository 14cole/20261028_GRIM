"""Relate signed physical interior fields to currents and complete far returns."""
import numpy as np
import pandas as pd
from fields17 import P,H,R16,SPACES,TAGS,TEST,norm,error
from verify17 import read,audit,timing,locations
from surface import integrate
from results import base,db,observed

PART={'body':slice(0,93),'fin':slice(93,111)}
REFERENCE=['F871','W1']
ZERO='T8 zero'
PAIR={'down':('center','low'),'up':('center','high'),'across':('low','high')}

def rms(y,axis=None):return np.sqrt(np.mean(abs(y)**2,axis=axis))
def align(x,y):return abs(np.vdot(x,y))/(norm(x)*norm(y))
def cols(x):
    y=x.reshape(-1,108)
    return np.tile(y,4).ravel()

def quantities(z,f):
    e={k:z[k+'_E'][1] for k in SPACES}
    g={k:z[k+'_E'][0] for k in SPACES}
    a={k:f[k+'_amp'] for k in SPACES}
    for i,k in enumerate(REFERENCE):
        e[k]=z['controls'][i]
        a[k]=z['ref'][2*i]
    q=z['T8_q']
    e[ZERO]=e['T8']+z['Hp'][1,:,None]*q
    g[ZERO]=g['T8']+z['Hp'][0,:,None]*q
    change=z['drive']*q/(4*np.pi)
    a[ZERO]=a['T8']+np.tile(change.reshape(18,3,2),(4,1,1))
    remain=z['T8_root']-z['Rp'][:,None]*q
    assert norm(z['signature'].conj()@remain)<1.e-10*norm(q)
    return e,g,a

def rows(tag,z,f):
    e,g,a=quantities(z,f)
    obs=[];probes=[]
    old=pd.read_csv(R16/'R1/levels.csv.gz')
    historic=old[old.method=='T8']
    if tag=='center':
        np.testing.assert_allclose(db(a['F871']).ravel(),historic.ref_dBsm,atol=1.e-9)
    refs=db(z['ref'])
    baseline=db(a['T8'])
    for k in e:
        q=observed(a[k],a['F871'])
        q['method']=k
        q['GHz']=TAGS[tag]
        q['reference_real_m']=a['F871'].real.ravel()
        q['reference_imag_m']=a['F871'].imag.ravel()
        q['real_m']=a[k].real.ravel()
        q['imag_m']=a[k].imag.ravel()
        q['T8_dBsm']=baseline.ravel()
        q['minus_T8_dB']=q.level_dBsm-q.T8_dBsm
        q['W1_dBsm']=refs[2].ravel()
        q['minus_W1_dB']=q.level_dBsm-q.W1_dBsm
        q['W1_over3']=q.minus_W1_dB.abs()>3
        q['W1_span_dB']=(q.W1_dBsm-q.ref_dBsm).abs()
        q['five_range_dB']=np.ptp(refs,axis=0).ravel()
        q['five_agree']=q.five_range_dB<=.5
        if tag=='center':q['eight_range_dB']=historic.eight_range_dB.to_numpy()
        both=(q.T8_dBsm-q.ref_dBsm).abs()>3
        both1=(q.T8_dBsm-q.W1_dBsm).abs()>3
        q['gain']=both&~q.over3
        q['loss']=~both&q.over3
        q['W1_gain']=both1&~q.W1_over3
        q['W1_loss']=~both1&q.W1_over3
        q['miss_both']=q.over3&q.W1_over3
        q['phase_T8_deg']=np.angle(a[k]/a['T8'],deg=True).ravel()
        q['held_column']=np.tile(TEST,4)
        for part,s in PART.items():
            v=e[k][s]
            q[part+'_rms']=cols(rms(v,0))
            b=base().iloc[:108].copy()
            b['GHz']=TAGS[tag]
            b['method']=k
            b['part']=part
            b['held_column']=TEST
            b['rms']=rms(v,0)
            b['peak_component']=abs(v).max(axis=0)
            b['incident_rms']=rms(z['incident'][s],0)
            b['T8_rms']=rms(e['T8'][s],0)
            b['smaller']=b.rms<b.T8_rms
            b['F871_rms']=rms(e['F871'][s],0)
            b['W1_rms']=rms(e['W1'][s],0)
            b['F871_difference_rms']=rms(v-e['F871'][s],0)
            if k in g:
                b['integration_rms']=rms(v-g[k][s],0)
                b['integration_peak']=abs(v-g[k][s]).max(axis=0)
            probes.append(b)
        obs.append(q)
    return pd.concat(obs,ignore_index=True),pd.concat(probes,ignore_index=True)

def strength(tag,z,f):
    detail=[]
    for name in ['T8','T8c','T12']:
        v=z[name+'_sv']
        r=z[name+'_Rv']
        h=z[name+'_Hv'][1]
        m=f[name+'_sv_coeff']
        rec=dict(GHz=TAGS[tag],method=name,root_length=norm(r),current_length=norm(v),
                 response_length=norm(m),sigma=float(f[name+'_sv_singular']),
                 align_u=align(r,z['signature']),align_p=align(v,z['p']),align_Rp=align(r,z['Rp']),
                 align_Hp=align(h,z['Hp'][1]),align_q=align(m,z[name+'_q']),
                 current_response=norm(z['p']),beta_real=z['beta'].real.item(),
                 beta_imag=z['beta'].imag.item(),p_align_u=align(z['Rp'],z['signature']))
        for part,sl in PART.items():
            rec[part+'_align_Hp']=align(h[sl],z['Hp'][1,sl])
            rec[part+'_per_current']=rms(h[sl])/norm(v)
            rec[part+'_per_flux']=rms(h[sl])/norm(r)
            rec[part+'_p_per_current']=rms(z['Hp'][1,sl])/norm(z['p'])
            rec[part+'_mode_rms']=rms(h[sl,None]*m)
            rec[part+'_actual_rms']=rms(z[name+'_E'][1,sl])
        detail.append(rec)
    return detail

def decomposition(tag,z):
    """At fixed solved currents compare signed sums and omitted sources."""
    rows=[]
    for k in SPACES:
        for part,s in PART.items():
            g=z['incident'][s]
            b=z[k+'_band'][s]
            r=z[k+'_ends'][s]
            rows.append(dict(GHz=TAGS[tag],method=k,part=part,incident=rms(g),band=rms(b),
                ends=rms(r),no_ends=rms(g-b),no_band=rms(g-r),reversed=rms(g+b+r),
                total=rms(g-b-r),in_phase=np.vdot(b,r).real/(norm(b)*norm(r))))
    return rows

def spatial(tag,z):
    d=locations()
    x=z['T8_E'][1].reshape(37,3,108)
    a=z['Hp'][1].reshape(37,3)
    q=z['T8_q']
    d['GHz']=TAGS[tag]
    d['Hp_per_current']=rms(a,1)/norm(z['p'])
    d['T8_rms']=rms(x,(1,2))
    d['component_rms']=rms(a[:,:,None]*q,(1,2))
    d['zero_rms']=rms(x+a[:,:,None]*q,(1,2))
    for j,k in enumerate(REFERENCE):d[k+'_rms']=rms(z['controls'][j].reshape(37,3,108),(1,2))
    for k in SPACES[1:]:d[k+'_rms']=rms(z[k+'_E'][1].reshape(37,3,108),(1,2))
    return d

def transfer(data):
    """Use one fixed 10 GHz spatial vector for all tests and both offsets."""
    table=[];summary=[]
    H0=data['center'][0]['Hp'][1]
    for pair,(a,b) in PAIR.items():
        y,w=data[a]
        z,f=data[b]
        e=quantities(y,w)[0];g=quantities(z,f)[0]
        for k in SPACES:
            dq=z[k+'_q']-y[k+'_q']
            root=z[k+'_root']-y[k+'_root']
            for part,s in PART.items():
                x=g[k][s]-e[k][s]
                pred=-H0[s,None]*dq
                gap=x-pred
                d=base().iloc[:108].drop(columns=['GHz']).copy()
                d['step']=pair;d['method']=k;d['part']=part;d['held_column']=TEST
                d['first_GHz']=TAGS[a];d['last_GHz']=TAGS[b]
                d['dq_real']=dq.real;d['dq_imag']=dq.imag
                d['actual_rms']=rms(x,0)
                d['predicted_rms']=rms(pred,0)
                d['error_rms']=rms(gap,0)
                d['root_change']=np.linalg.norm(root,axis=0)
                for l in REFERENCE+[ZERO]:d[l+'_rms']=rms(g[l][s]-e[l][s],0)
                table.append(d)
                for name,u in [('all',np.ones_like(TEST)),('even',~TEST),('odd',TEST)]:
                    obs,model=x[:,u],pred[:,u]
                    diff=root[:,u]
                    summary.append(dict(step=pair,method=k,part=part,columns=name,n=u.sum(),
                        actual_rms=rms(obs),predicted_rms=rms(model),error_rms=rms(obs-model),
                        relative=error(model,obs),in_phase=np.vdot(obs,model).real/norm(obs)/norm(model),
                        root_relative=error(y['signature'][:,None]*dq[u],diff),
                        root_step=norm(diff)/norm(y[k+'_root'][:,u]),dq_norm=norm(dq[u]),
                        zero_rms=rms((g[ZERO][s]-e[ZERO][s])[:,u]),
                        plain_rms=rms((g['F871'][s]-e['F871'][s])[:,u]),
                        W1_rms=rms((g['W1'][s]-e['W1'][s])[:,u])))
    return pd.concat(table,ignore_index=True),pd.DataFrame(summary)

def summary(d,by):
    return d.groupby(['GHz','method']+by,sort=False).agg(
        n=('az_deg','size'),median_dB=('abs_dB','median'),max_dB=('abs_dB','max'),
        over_half=('over_half','sum'),over3=('over3','sum'),gain=('gain','sum'),loss=('loss','sum'),
        W1_over3=('W1_over3','sum'),W1_gain=('W1_gain','sum'),W1_loss=('W1_loss','sum'),
        miss_both=('miss_both','sum'),agree_count=('five_agree','sum'),
        peak_depth_dB=('depth_dB','max')).reset_index()

def interior(d,by):
    return d.groupby(['GHz','method','part']+by,sort=False).agg(n=('az_deg','size'),
        global_rms=('rms',lambda v:rms(v.to_numpy())),mean_rms=('rms','mean'),
        max_rms=('rms','max'),peak_component=('peak_component','max'),
        smaller=('smaller','sum'),integration_max=('integration_peak','max')).reset_index()

def results():
    data={tag:read(tag) for tag in TAGS}
    diagnostics=[];cost=[];cases=[];probes=[];spectra=[];sites=[]
    partitions=[];sources=[]
    for tag,(z,f) in data.items():
        diagnostics.append(audit(tag,z,f))
        cost.append(timing(tag,z,f))
        d,b=rows(tag,z,f)
        cases.append(d)
        probes.append(b)
        spectra.extend(strength(tag,z,f))
        partitions.extend(integrate(z,f))
        sources.extend(decomposition(tag,z))
        sites.append(spatial(tag,z))
    tr,ts=transfer(data)
    d=pd.concat(cases,ignore_index=True)
    b=pd.concat(probes,ignore_index=True)
    assert len(d)==3*8*432 and len(b)==3*8*2*108
    for j in [d,b,tr,ts]:
        assert not np.isinf(j.select_dtypes(include='number')).any().any()
    return {'levels.csv.gz':d,'summary.csv':summary(d,[]),'cuts.csv':summary(d,['el_deg','pol']),
            'depth.csv':summary(d,['bin_dB']),'agreement.csv':summary(d,['five_agree']),
            'probes.csv.gz':b,'inside.csv':interior(b,[]),'inside_cuts.csv':interior(b,['el_deg','pol']),
            'transfer.csv.gz':tr,'transfer.csv':ts,'directions.csv':pd.DataFrame(spectra),
            'checks.csv':pd.DataFrame(diagnostics),'timing.csv':pd.DataFrame(cost),
            'sites.csv':pd.concat(sites,ignore_index=True),'surface.csv':pd.DataFrame(partitions),
            'sources.csv':pd.DataFrame(sources)}
