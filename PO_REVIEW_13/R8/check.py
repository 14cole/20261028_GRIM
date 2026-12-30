"""Apply both Round 12 triangular conventions to a second drawing at 10 GHz."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
HERE=Path(__file__).resolve().parent
P=HERE.parent
ROOT=P.parent
R9=ROOT/'PO_REVIEW_9/R2'
sys.path.insert(0,str(ROOT/'PO_REVIEW_12/R2'))
import analyze as a
def coupled(case,side):
    if case=='A':
        file=R9/('wall/fields_6_10_16_s3_wall.npz' if side=='T' else 'fields_6_10_16_s3_reverse.npz')
    else:file=HERE/('fields_6_10_16_B_'+('wall' if side=='T' else 'reverse')+'.npz')
    v=np.load(file)
    np.testing.assert_array_equal(v['mode'],[32,40])
    np.testing.assert_allclose(v['seams'],[.2159,.0381],atol=1.e-12)
    assert v['root_xyz'].shape==(168,2,3) and v['meridian']==733
    span=9 if case=='A' else 11
    assert v['triangles']==4176+4*(84*span+108)
    assert max(v['residual'])<1.e-9 and max(v['sym'])<1.e-9 and v['projection']<1.e-9
    u=v['amp']
    np.testing.assert_array_equal(u,np.tile(u[:,:18],(1,4,1,1)))
    return v

def key(x):
    a=np.round(x.reshape(-1,6),10)
    return a[np.lexsort(a.T)]

def region(v,by):
    out=[]
    for tag in ['all','stable','joint','both']:
        for i,d in v[v[tag]].groupby(by,sort=False):
            row=dict(selection=tag,**dict(zip(by,i)),n=len(d))
            for name in ['po','option','T','F']:
                m=d[name+'_miss']
                row[name+'_miss']=m.sum()
                row[name+'_gain']=(d.po_miss&~m).sum()
                row[name+'_loss']=(~d.po_miss&m).sum()
                row[name+'_both_miss']=(m&d[name+'_miss_S24']).sum()
            row['flip_gain']=(d.T_miss&~d.F_miss).sum()
            row['flip_loss']=(~d.T_miss&d.F_miss).sum()
            row['flip_over3']=(abs(d.flip_dB)>3).sum()
            row['flip_max']=abs(d.flip_dB).max()
            row['agreed']=(abs(d.flip_dB)<=.5).sum()
            row['agree_but_miss']=((abs(d.flip_dB)<=.5)&d.T_miss&d.F_miss).sum()
            out.append(row)
    return pd.DataFrame(out)
def changes(d):
    z=pd.read_csv(P/'R5/changes.csv.gz').query("field=='amp'").reset_index(drop=True)
    for k in ['T','F']:
        for case in ['A','B']:
            s=d[d.case==case].reset_index(drop=True)
            np.testing.assert_allclose(z['F871_'+case+'_dBsm'],s.ref_dBsm,atol=1.e-10)
            z[k+'_'+case+'_dBsm']=s[k+'_dBsm']
        z[k+'_change_dB']=z[k+'_B_dBsm']-z[k+'_A_dBsm']
        z[k+'_error_dB']=z[k+'_change_dB']-z.F871_change_dB
        z[k+'_right']=z[k+'_change_dB']*z.F871_change_dB>0
    z['same_direction']=z.T_change_dB*z.F_change_dB>0
    z['within_half']=abs(z.T_change_dB-z.F_change_dB)<=.5
    # Score decisions made without reference fields on the same rows.
    z['all']=True
    z['prediction_over_half']=(z.T_change_dB.abs()>.5)&(z.F_change_dB.abs()>.5)
    key=['az_deg','el_deg','pol']
    r4=pd.read_csv(P/'R4/roots.csv')
    for k in key:np.testing.assert_array_equal(r4[k],z[k])
    def extra(k):return a.db(np.load(P/k)['amp']).ravel()
    oldlow=z.envelope_low_dB.to_numpy();oldhigh=z.envelope_high_dB.to_numpy()
    a2=np.stack([extra('R3/chord40.npz'),extra('R4/T3.npz')])
    z['eight_low']=np.minimum(oldlow,np.minimum(z.F871_B_dBsm,z.S24_B_dBsm)-a2.max(0))
    z['eight_high']=np.maximum(oldhigh,np.maximum(z.F871_B_dBsm,z.S24_B_dBsm)-a2.min(0))
    z['eight_joint']=z.historical_joint & r4.joint & ((z.eight_low>.5)|(z.eight_high<-.5))
    rows=[]
    for gate in ['all','prediction_over_half','eligible','both_joint','historical_joint','historical_complex','eight_joint']:
        use=z[gate] if gate in ['all','prediction_over_half'] else z.eligible&z[gate]
        for part,t in z[use].groupby('region'):
            r=dict(selection=gate,region=part,n=len(t))
            for k in ['po','option','T','F']:
                r[k+'_right']=t[k+'_right'].sum()
                r[k+'_off3']=(abs(t[k+'_error_dB'])>3).sum()
            r.update(same=t.same_direction.sum(),T_same_off3=(t.same_direction&(t.T_error_dB.abs()>3)).sum(),
                     F_same_off3=(t.same_direction&(t.F_error_dB.abs()>3)).sum(),same_wrong=(t.same_direction&~t.T_right).sum(),
                     close=t.within_half.sum(),close_wrong=(t.within_half&~t.T_right&~t.F_right).sum())
            rows.append(r)
    return z,pd.DataFrame(rows)

def plot(z):
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(4,3,figsize=(15,10),layout='constrained',sharex=True)
    r=z[z.az_deg==0]
    for i,p in enumerate(['VV','HH']):
        for j,e in enumerate(a.EL):
            v=z[(z.pol==p)&(z.el_deg==e)]
            t,w=ax[2*i:2*i+2,j]
            t.set_title(f'10 GHz     {p}     {e:g}° elevation')
            for k,col in zip(['F871','S24','T','F'],['#192e46','#6081b3','#007368','#bc4716']):
                t.plot(v.az_deg,v[k+'_change_dB'],color=col,label=k,lw=1.3)
                if k in ['T','F']:
                    w.plot(v.az_deg,v[k+'_error_dB'],color=col,lw=1.3)
                    s=v[v.eligible]
                    w.scatter(s.az_deg,s[k+'_error_dB'],color=col,s=9)
            w.axhspan(-3,3,color='#ecf5eb')
            if j==0:
                t.set_ylabel('B minus A (dB)');w.set_ylabel('Error vs F871 (dB)')
            for y in [t,w]:
                y.axhline(0,lw=.6,c='gray');y.grid(alpha=.2)
                y.set_xticks(range(0,361,60));y.set_xlim(-2,360)
            if i:w.set_xlabel('Azimuth (degrees)')
    fig.legend(*ax[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
    fig.savefig(HERE/'change.png',dpi=145)
    plt.close(fig)
def run(draw):
    allrows=[];times=[]
    paired=pd.read_csv(P/'R5/changes.csv.gz').query("field=='amp'").reset_index(drop=True)
    for case in ['A','B']:
        if case=='A':x=a.load(56,False);y=a.field(ROOT/'PO_REVIEW_12/R7/span24.npz',False)
        else:x,y=[a.field(P/f'R5/{k}.npz',False) for k in ['F871','S24']]
        T,F=[coupled(case,k) for k in ['T','F']]
        def sorted_edges(z):
            y=np.round(z['root_xyz'],10)
            return key(np.array([sorted(q.tolist()) for q in y]))
        np.testing.assert_allclose(sorted_edges(T),sorted_edges(F),atol=1.e-10)
        tags=['T','F','S24','F871']
        data=[{'amp':T['amp'][-1]},{'amp':F['amp'][-1]},y,x]
        t=a.table(tags,data,'amp').drop(columns=['all_range_dB','last_range_dB','last_max_phase_deg','last_max_rel'])
        assert len(t)==432
        t['case']=case
        t['region']=np.where(t.el_deg==0,'broadside','oblique')
        t['all']=True
        t['range_dB']=abs(t.S24_dB)
        t['stable']=t.range_dB<=.5
        t['joint']=t.stable
        t['both']=t.joint
        for field in ['amp','bare','increment']:
            t['joint']&=(abs(a.db(y[field])-a.db(x[field])).ravel()<=.5)
            t['both']&=t.joint&(abs(y[field]/x[field]-1).ravel()<=1-10**(-.5/20))
        for k in ['po','option']:
            t[k+'_dBsm']=paired[k+'_'+case+'_dBsm']
            t[k+'_dB']=t[k+'_dBsm']-t.ref_dBsm
        for k in ['po','option','T','F']:
            t[k+'_miss']=abs(t[k+'_dB'])>3
            t[k+'_miss_S24']=abs(t[k+'_dBsm']-t.S24_dBsm)>3
        t['flip_dB']=t.F_dBsm-t.T_dBsm
        for k,v in [('T',T),('F',F)]:
            u=v['amp']
            delta=a.db(u[1])-a.db(u[0])
            t[k+'_32_dBsm']=a.db(u[0]).ravel()
            t[k+'_cap_dB']=delta.ravel()
            t[k+'_cap_phase']=a.phase(u[1],u[0]).ravel()
            times.append(dict(case=case,method=k,triangles=int(v['triangles']),band_currents=int(v['rows']),
                cpu_s=v['cpu_s'][-1],wall_s=v['wall_s'][-1],MiB=v['peak_MiB'][-1],max_res=v['residual'].max(),
                cap_dB=abs(delta).max(),cap_over3=(abs(delta)>3).sum(),max_body_condition=v['body_cond'].max()))
        allrows.append(t)
        if draw:a.plot(HERE/(case+'.png'),tags,data,'amp',case+' whole')
    d=pd.concat(allrows,ignore_index=True)
    z,g=changes(d)
    if draw:plot(z)
    assert g.query("selection=='eligible' and region=='oblique'").n.item()==188
    for fn,v in [('levels.csv.gz',d),('timing.csv',pd.DataFrame(times)),('methods.csv',region(d,['case','all'])),
            ('by_region.csv',region(d,['case','region'])),('cuts.csv',region(d,['case','el_deg','pol'])),
            ('depth.csv',region(d,['case','depth_bin'])),('change.csv',z),('design.csv',g)]:
        a.saved(HERE,fn,v,draw)
    print('Verified A and B levels, two diagonal choices, modal cutoffs and design changes.')
if __name__=='__main__':run('generate' in sys.argv[1:])
