"""Score fields, reference sensitivity and numerical stability separately."""
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from cases import *
methods=('stock','checked','taper','union')
colors={'stock':'#666e78','checked':'#bb490b','taper':'#006c71','union':'#8153a7'}
labels={'stock':'Stock','checked':'Stock and CheckedJoints','taper':'Taper','union':'One solid'}
cost=[]
table=[]
jumps=[]
profiles=[]
def reference(case):
    fields=[]
    for k in range(3):
        rows=[]
        for um in [0,1]:
            with np.load(HERE/f'{case}_{k}_{um}.npz') as z:
                assert np.array_equal(z['az'],AZ)
                rows.append(z['amp'][:,:,0,:2])
                dg=z['diag']
                cost.append(dict(case=case,grid=k,offset_um=um,triangles=int(z['faces']),
                    unknowns=int(dg[0,1]),median_mm=z['edge_mm'][0],max_mm=z['edge_mm'][1],
                    area_m2=z['area_volume'][0],volume_m3=z['area_volume'][1],
                    efie_rcond=dg[0,4],cfie_rcond=dg[1,4],cpu_s=dg[-1,3],
                    wall_s=float(z['wall_s']),peak_MiB=float(z['peak_MiB'])))
        fields.append(rows)
    return db(np.array(fields))

def analyze(case):
    fw=reference(case) # mesh, height, equation, az, pol
    _,freq,el,cut,_=geometry(case,0)
    primary=fw[-1,:,0]
    depth=primary.max(axis=1,keepdims=True)-primary
    spread=np.ptp(fw[1:],axis=(0,2))
    both=np.max(spread,axis=0)<=.5
    jump=fw[:,1]-fw[:,0]
    js=np.ptp(jump,axis=(0,1))
    refjump=jump[-1,0]
    with np.load(HERE/f'{case}_po.npz') as z:
        step=z['offsets']
        idx=np.where((step==0)|(step==1))[0]
        assert np.array_equal(step[idx],[0.,1.])
        for n,b in [('one',''),('auto','_auto')]:
            arr={k:z[k+b] if b else z[k][idx] for k in [*methods,'kept','suppressed']}
            po={k:db(v) for k,v in arr.items()}
            batch={k:db(z[k+'_batch'+b]) for k in ('stock','checked','taper')}
            for s,az,pol in np.ndindex(primary.shape):
                key=s,az,pol
                r=dict(case=case,GHz=freq,bounce=n,offset_um=s,step_mm=cut+s*.001,az_deg=AZ[az],
                       el_deg=el,pol=['VV','HH'][pol],reference_dBsm=primary[key],depth_dB=depth[key],
                       range_dB=spread[key],all_range_dB=np.ptp(fw[:,s,:,az,pol]),
                       screened=spread[key]<=.5,paired=both[az,pol])
                for k,j in np.ndindex(3,2):
                    r[f'{["EFIE","CFIE"][j]}_{k}']=fw[k,s,j,az,pol]
                for m in methods:
                    r[m]=po[m][key]
                    r[m+'_diff']=po[m][key]-primary[key]
                    r[m+'_miss']=abs(r[m+'_diff'])>3
                    r[m+'_inside_all']=np.max(abs(po[m][key]-fw[1:,s,:,az,pol]))<=3
                    r[m+'_outside_all']=np.min(abs(po[m][key]-fw[1:,s,:,az,pol]))>3
                    if m in batch:
                        r[m+'_batch']=batch[m][key]
                        r[m+'_batch_diff']=batch[m][key]-po[m][key]
                r['gain']=r['checked_miss'] and not r['taper_miss']
                r['loss']=r['taper_miss'] and not r['checked_miss']
                r['gain_all']=r['checked_outside_all'] and r['taper_inside_all']
                r['loss_all']=r['taper_outside_all'] and r['checked_inside_all']
                r['worse']=abs(r['taper_diff'])>abs(r['checked_diff'])
                table.append(r)
            for az,pol in np.ndindex(js.shape):
                key=az,pol
                r=dict(case=case,GHz=freq,bounce=n,az_deg=AZ[az],el_deg=el,pol=['VV','HH'][pol],
                       start_dBsm=primary[0][key],next_dBsm=primary[1][key],depth_dB=depth[0][key],
                       reference_change=refjump[key],change_range=js[key],paired=both[key])
                for k,j in np.ndindex(3,2):
                    r[f'{["EFIE","CFIE"][j]}_{k}_change']=jump[k,j,az,pol]
                for m in methods:
                    r[m+'_change']=po[m][1][key]-po[m][0][key]
                    r[m+'_diff']=r[m+'_change']-r['reference_change']
                    r[m+'_miss']=abs(r[m+'_diff'])>3
                r['gain']=r['checked_miss'] and not r['taper_miss']
                r['loss']=r['taper_miss'] and not r['checked_miss']
                jumps.append(r)
            if n=='one' and case=='B':
                old=pd.read_csv(ROOT/'PO_REVIEW_3/R5/evidence/jump.csv')
                old=old[old['shape']=='B'].sort_values(['az_deg','pol'],ascending=[True,False])
                for y,col in enumerate(['cutoff_trial_dBsm','next_trial_dBsm']):
                    np.testing.assert_allclose(po['checked'][y].ravel(),old[col].to_numpy(),atol=1e-9,rtol=0)
            # Verify representation by complex interpolation between both hard choices.
            offsets=step if not b else step[idx]
            x=np.clip((offsets/(cut*1000)+HALF)/(2*HALF),0.,1.)[:,None,None]
            retained=x*x*(3-2*x)
            blend=(1-retained)*z['suppressed'+b]+retained*z['kept'+b]
            err=db(z['taper'+b])-db(blend)
            print(case,n,'two-field equivalent max dB, m',np.max(abs(err)),np.max(abs(z['taper'+b]-blend)))
            for j,az,p in np.ndindex(blend.shape):
                r=dict(case=case,GHz=freq,bounce=n,az_deg=AZ[az],el_deg=el,pol=['VV','HH'][p],
                       offset_um=offsets[j],retained=retained[j,0,0],equivalence_dB=err[j,az,p])
                for name in [*methods,'kept','suppressed']:
                    r[name]=db(z[name+b][j,az,p])
                r['blend']=db(blend[j,az,p])
                profiles.append(r)
            plot(case,n,freq,el,primary,fw,po,both,refjump,spread)
        print(case,'observed solver changes max',np.max(abs(jump)),'max range in changes',np.max(js))

def plot(case,b,freq,el,ref,fw,po,mask,jump,spread):
    np.testing.assert_allclose(po['stock'],po['checked'],rtol=0,atol=1e-9)
    fig,axes=plt.subplots(5,2,figsize=(13,12),layout='constrained',sharex=True)
    for j,p in enumerate(['VV','HH']):
        for i,s in enumerate(['cutoff','+1 μm']):
            top,bot=axes[2*i:2*i+2,j]
            top.set_title(f'{case} · {b} · {freq:g} GHz · elevation {el:g}° · {p} · {s}')
            top.plot(AZ,ref[i,:,j],color='#162439',lw=2.2,label='Fine EFIE')
            top.plot(AZ,fw[-1,i,1,:,j],color='#768696',lw=1.2,ls=':',label='Fine CFIE')
            for name in ('union','checked','taper'):
                v=po[name][i,:,j]
                top.plot(AZ,v,color=colors[name],lw=1.2,label=labels[name])
                diff=v-ref[i,:,j]
                bot.plot(AZ,diff,color=colors[name],lw=1.)
                use=spread[i,:,j]<=.5
                bot.scatter(AZ[use],diff[use],color=colors[name],s=12)
            bot.axhspan(-3,3,color='#e0ece5',zorder=-1)
            if not j:
                top.set_ylabel('RCS (dBsm)')
                bot.set_ylabel('Error (dB)')
        a=axes[-1,j]
        a.plot(AZ,jump[:,j],color='#162439',lw=2.2)
        a.axhspan(-3,3,color='#e0ece5',zorder=-1)
        for name in ('union','checked','taper'):
            v=po[name][:,:,j]
            a.plot(AZ,v[1]-v[0],color=colors[name],lw=1.1)
        if not j:a.set_ylabel('+1 μm − cutoff (dB)')
        a.set_xlabel('Azimuth (degrees)')
        for x in axes[:,j]:
            x.grid(alpha=.2)
            x.set_xticks(range(0,361,60))
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(HERE/f'{case}_{b}.png',dpi=125)
    plt.close(fig)

def summary(frame,change=False,by_depth=False):
    rows=[]
    select='paired' if change else 'screened'
    frame=frame.copy()
    frame['from_dB']=10*(frame.depth_dB//10).astype(int)
    keys=['case','bounce']+(['from_dB'] if by_depth else [])
    for key,z in frame.groupby(keys):
        for name,u in [('all',z),('screened',z[z[select]])]:
            for p,g in [('both',u),('VV',u[u.pol=='VV']),('HH',u[u.pol=='HH'])]:
                if not len(g):continue
                r={**dict(zip(keys,key)), 'set':name,'pol':p,'looks':len(g),
                    'gain':g.gain.sum(),'loss':g.loss.sum()}
                for m in methods:
                    r[m+'_miss']=g[m+'_miss'].sum()
                    r[m+'_max_error']=g[m+'_diff'].abs().max()
                    if change:r[m+'_max_change']=g[m+'_change'].abs().max()
                    else:r[m+'_median_abs_error']=g[m+'_diff'].abs().median()
                if change:r['max_ref_change']=g.reference_change.abs().max()
                else:
                    r['gain_all']=g.gain_all.sum()
                    r['loss_all']=g.loss_all.sum()
                    r['worse']=g.worse.sum()
                rows.append(r)
    return pd.DataFrame(rows)

def chart(data):
    f,axes=plt.subplots(1,2,figsize=(11,4),layout='constrained')
    for a,case in zip(axes,N):
        r=data[(data.case==case)&(data.bounce=='one')]
        g=pd.DataFrame(jumps)
        g=g[(g.case==case)&(g.bounce=='one')]
        row=g.loc[g.checked_change.abs().idxmax()]
        r=r[(r.az_deg==row.az_deg)&(r.pol==row.pol)]
        a.set_title(f'{case} · {row.GHz:g} GHz · {row.az_deg:g}° az · {row.el_deg:g}° el · {row.pol}')
        a.axvspan(-5,5,alpha=.45,color='#dee8e5')
        for m in ('checked','union','taper'):
            a.plot(r.offset_um/(geometry(case,0)[3]*10),r[m],lw=1.5,marker='.',color=colors[m],label=labels[m])
        a.scatter([0,1/(geometry(case,0)[3]*10)],[row.start_dBsm,row.next_dBsm],marker='x',c='#162439',s=60,lw=2,label='Fine EFIE')
        a.grid(alpha=.2)
        a.set_xlabel('Height relative to cutoff (%)')
    axes[0].set_ylabel('RCS (dBsm)')
    f.legend(*axes[0].get_legend_handles_labels(),loc='outside upper center',ncol=4,frameon=False)
    f.savefig(HERE/'transition.png',dpi=140)
    plt.close(f)

if __name__=='__main__':
    for name in N:analyze(name)
    prof=pd.DataFrame(profiles)
    np.testing.assert_allclose(prof.stock,prof.checked,rtol=0,atol=1.e-9)
    chart(prof)
    outputs=dict(levels=pd.DataFrame(table),changes=pd.DataFrame(jumps),
                 profiles=prof,fullwave_cost=pd.DataFrame(cost))
    for name in ['levels','changes']:
        for by_depth in (True,False):
            outputs[name+('_depth' if by_depth else '_summary')]=summary(outputs[name],name=='changes',by_depth)
    for key,frame in outputs.items():frame.to_csv(HERE/(key+'.csv'),index=False,float_format='%.12g')
    for n in ('levels','changes'):
        g=outputs[n+'_summary']
        print(g[g.pol=='both'].round(5).to_string(index=False))
