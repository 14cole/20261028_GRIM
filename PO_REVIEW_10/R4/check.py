"""Audit the coherent split of complex field disagreement, including every grid control."""
import sys
import numpy as np
import pandas as pd
from contrast import test,error_chart
from fields import HERE,NINE,controls,pair,db,c,frame,terms

def one(shape,f,grid,data,draw):
    tags,R,B,G=data
    T,H,times=pair(shape,f,grid)
    U=T-H
    I=R-B
    e,b,i=terms(T,H,R,B)
    base=db(R)
    z=frame(shape,f,base)
    z['grid']=grid
    z['cancel_dB']=20*np.log10(((abs(B[0])+abs(I[0]))/abs(R[0])).ravel())
    z['ref_phase_deg']=np.angle(R[0],deg=True).ravel()
    z['ref_phase_range_deg']=np.ptp(np.angle(R/R[0],deg=True),axis=0).ravel()
    for label,a0 in [('total',T),('aligned',U+B[0]),('smooth',U+G)]:
        z[label+'_dBsm']=db(a0).ravel()
        z[label+'_dB']=(db(a0)-base[0]).ravel()
        z[label+'_phase_deg']=np.angle(a0/R[0],deg=True).ravel()
        z[label+'_over3']=abs(z[label+'_dB'])>3
    for label,trial,ref in [('bare',H,B),('increment',U,I)]:
        z[label+'_range_dB']=np.ptp(db(ref),axis=0).ravel()
        z[label+'_ref_dBsm']=db(ref[0]).ravel()
        z[label+'_dBsm']=db(trial).ravel()
        z[label+'_dB']=(db(trial)-db(ref[0])).ravel()
        z[label+'_phase_deg']=np.angle(trial/ref[0],deg=True).ravel()
    # Relative magnitudes in mm avoid conflating level differences with field differences.
    for label,term in [('e',e),('b',b),('i',i)]:
        z[label+'_mm']=1000*abs(term[0]).ravel()
        z[label+'_real_mm']=1000*term[0].real.ravel()
        z[label+'_imag_mm']=1000*term[0].imag.ravel()
    z['cross_mm2']=2e6*(b[0]*np.conj(i[0])).real.ravel()
    np.testing.assert_allclose(z.e_mm**2,z.b_mm**2+z.i_mm**2+z.cross_mm2,rtol=1e-9,atol=1e-10)
    z['cancel_errors']=z.cross_mm2<0
    z['increment_larger']=z.i_mm>z.b_mm
    z['increment_larger_every_grid']=np.all(abs(i)>abs(b),axis=0).ravel()
    z['bare_larger_every_grid']=np.all(abs(i)<abs(b),axis=0).ravel()
    other=[]
    for j,tag in enumerate(tags):
        line=z[['shape','GHz','grid','az_deg','el_deg','pol','screened']].copy()
        line['control']=tag
        line['ref_dBsm']=base[j].ravel()
        line['ref_phase_deg']=np.angle(R[j],deg=True).ravel()
        line['total_dB']=(db(T)-base[j]).ravel()
        line['aligned_dB']=(db(U+B[j])-base[j]).ravel()
        line['smooth_dB']=(db(U+G)-base[j]).ravel()
        line['total_phase_deg']=np.angle(T/R[j],deg=True).ravel()
        line['aligned_phase_deg']=np.angle((U+B[j])/R[j],deg=True).ravel()
        for key,term in [('e',e),('b',b),('i',i)]:line[key+'_mm']=1000*abs(term[j]).ravel()
        line['cross_mm2']=2e6*(b[j]*np.conj(i[j])).real.ravel()
        other.append(line)
    if draw:
        c.chart(HERE,grid,shape,f,base,{'Unchanged':db(T),'Matched bare':db(U+B[0]),'Smooth bare':db(U+G)},3.,ref_name='Whole D')
    return z,pd.concat(other,ignore_index=True),times

def scores(d):
    energy=lambda k: np.mean(d[k+'_mm']**2)
    S={k:energy(k) for k in ['e','b','i']}
    den=S['e']
    result={k+'_rms_mm':v**.5 for k,v in S.items()}
    cross=d.cross_mm2.mean()
    np.testing.assert_allclose(S['b']+S['i']+cross,den,atol=1e-10)
    result.update(n=len(d),cross_mm2=cross,bare_projected_pct=100*(S['b']+.5*cross)/den,
        increment_projected_pct=100*(S['i']+.5*cross)/den,increment_larger=(d.i_mm>d.b_mm).sum(),
        cancel_errors=(d.cross_mm2<0).sum())
    old=d.total_dB.abs()
    for field in ['total','aligned','smooth']:
        err=d[field+'_dB'].abs()
        result.update({field+'_'+k:v for k,v in dict(over3=(err>3).sum(),over_half=(err>.5).sum(),
            max_dB=err.max(),worse=(err>old+1e-6).sum(),gained=((err<=3)&(old>3)).sum(),
            lost=((err>3)&(old<=3)).sum()).items()})
    return result

def pooled(z):
    rows=[]
    for grid,d in z.groupby('grid'):
        for key,mask in [('all',d.GHz>0),('broadside',d.el_deg==0),('screened',d.screened),
                         ('screened_oblique',d.screened&(d.el_deg!=0))]:
            t=d[mask]
            for which,x in [('combined',t),('HH',t[t.pol=='HH']),('VV',t[t.pol=='VV'])]:
                rows.append(dict(grid=grid,scope=key,pol=which,
                   always_larger_increment=x.increment_larger_every_grid.sum(),
                   always_larger_bare=x.bare_larger_every_grid.sum(),
                   max_phase_deg=x.total_phase_deg.abs().max(),**scores(x)))
    return pd.DataFrame(rows)

def groups(d,by):
    out=[]
    for row,t in d.groupby(by):
        for name,x in [('all',t),('screened',t[t.screened]),('screened_oblique',t[t.screened&(t.el_deg!=0)])]:
            if len(x):
                out.append(dict(zip(by,row),scope=name,**scores(x)))
    return pd.DataFrame(out)

def ranking(z):
    keys=['GHz','grid','az_deg','el_deg','pol','control']
    x=z[z['shape']=='A'].merge(z[z['shape']=='B'],on=keys,suffixes=('_A','_B'),validate='one_to_one')
    out=x[keys].copy()
    out['pass_endpoints']=x.screened_A&x.screened_B
    out['ref_change_dB']=x.ref_dBsm_B-x.ref_dBsm_A
    for name in ['total','aligned','smooth']:
        change=x[name+'_dB_B']-x[name+'_dB_A']
        out[name+'_change_dB']=out.ref_change_dB+change
        out[name+'_error_dB']=change
        out[name+'_right']=out[name+'_change_dB']*out.ref_change_dB>0
    return out

def solve(draw):
    levels=[];controls_out=[];timing=[];raw={}
    for shape in 'AB':
        for f in (3,5):
            rr=raw[shape,f]=controls(shape,f)
            for grid in ['reduced','coupled']:
                z,d,t=one(shape,f,grid,rr,draw)
                levels.append(z);controls_out.append(d);timing.extend(t)
                old=NINE/('R1' if shape=='A' else 'R4')
                prev=pd.read_csv((old/'refined' if f==5 else old)/'levels.csv')
                prev=prev[prev.GHz==f]
                for k in ['az_deg','el_deg','pol','screened']:np.testing.assert_array_equal(z[k],prev[k])
                for k in ['ref_dBsm','depth_dB','range_dB']:np.testing.assert_allclose(z[k],prev[k],atol=1e-9)
                np.testing.assert_allclose(z.total_dB,prev[grid+'_dB'],atol=1e-9)
                if grid=='reduced' and (shape=='A' or f==5):
                    np.testing.assert_allclose(z.smooth_dB,prev.corrected_dB,atol=1e-9)
    z=pd.concat(levels,ignore_index=True)
    d=pd.concat(controls_out,ignore_index=True)
    assert len(z)==3456 and len(d)==17280
    pose=pd.concat([test(f,raw['A',f],raw['B',f],draw) for f in (3,5)],ignore_index=True)
    if draw:
        for shape in 'AB':
            for f in (3,5):error_chart(z,shape,f)
    else:
        assert sum(path.is_file() for path in HERE.glob('*.png'))==16
    base=['shape','GHz','grid']
    return {'pooled.csv':pooled(z),'common.csv':pose,'levels.csv.gz':z,'controls.csv.gz':d,'pairs.csv.gz':ranking(d),'timing.csv':pd.DataFrame(timing),
        'summary.csv':groups(z,base),'cuts.csv':groups(z,base+['el_deg','pol']),
        'depth.csv':groups(z,base+['depth_from_dB']),'sensitivity.csv':groups(d,base+['control'])}

if __name__=='__main__':
    draw='generate' in sys.argv[1:]
    for name,table in solve(draw).items():
        path=HERE/name
        if draw:
            mode={'method':'gzip','compresslevel':5,'mtime':0} if name.endswith('.gz') else None
            table.to_csv(path,index=False,compression=mode)
        pd.testing.assert_frame_equal(table,pd.read_csv(path),check_dtype=False,rtol=1e-9,atol=1e-9)
    print('Verified 3,456 matched endpoint decompositions, 17,280 paired grid comparisons and 8,640 paired changes.')
