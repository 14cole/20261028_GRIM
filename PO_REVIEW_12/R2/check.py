"""Check the fixed-root meridian sequence at 10 GHz from its complex fields."""
import sys
import numpy as np
import pandas as pd
from analyze import load,db,tiles,groups,saved,plot,shifts,table,HERE,BASE,CUT
names=['F527','F641','F756','F871']
def bands(levels,by):
    out=[]
    for i,x in levels.groupby(by):
        for name in names:
            err=abs(x[name+'_dB']);prev=abs(x['F527_dB'])
            out.append(dict(zip(by,i),grid=name,n=len(x),over3=(err>3).sum(),over_half=(err>.5).sum(),
                median=err.median(),maximum=err.max(),max_phase=abs(x[name+'_phase_deg']).max(),
                gained=((err<=3)&(prev>3)).sum(),lost=((err>3)&(prev<=3)).sum(),worse=(err>prev+1.e-6).sum(),
                all_half=(x.all_range_dB<=.5).sum(),last_half=(x.last_range_dB<=.5).sum(),
                last_three=(x.last_range_dB<=3).sum(),last_max=x.last_range_dB.max()))
    return pd.DataFrame(out)

def budget(a,b,first,second):
    # Magnitudes of the complex differences, summed for the two signs of m first.
    rows=[]
    x=b['bare_modes']-a['bare_modes']
    y=b['paired']-a['paired']
    z=b['arm_terms'].sum(0)-a['arm_terms'].sum(0)
    np.testing.assert_allclose(tiles((x+y).sum(0)+z),b['amp']-a['amp'],atol=1.e-11)
    for name,t in [('bare',x),('wall response',y),('wall with fins',x+y)]:
        for col,e in enumerate([-60,0,60]):
            for j,pol in enumerate(['VV','HH']):
                v=t[:,:,col,j]
                rms=np.sqrt(np.mean(abs(v)**2,axis=1))*1.e3
                for m,r in enumerate(rms):
                    rows.append(dict(first=first,second=second,field=name,el_deg=e,pol=pol,order=m,
                        mm=r,share=r/rms.sum(),leader=m==rms.argmax()))
    return pd.DataFrame(rows)

def graphic(d):
    import matplotlib.pyplot as plt
    fig,axes=plt.subplots(4,3,figsize=(14,9),layout='constrained',sharex=True)
    t=d[(d['first']=='F756')&(d.second=='F871')]
    for j,el in enumerate([-60,0,60]):
        for i,pol in enumerate(['VV','HH']):
            x=t[(t.el_deg==el)&(t.pol==pol)]
            ax=axes[2*i:2*i+2,j]
            ax[0].set_title(f'10 GHz   {pol}   {el:g}° elevation')
            for key,label,style,color in [('bare','Bare','--','#b34e1a'),('increment','Fin increment','-','#187660'),
                ('amp','Full','-','#162d4d'),('arms','Arms plus root traces',':','#814290'),('response','Wall response','-.','#3982b8')]:
                k=int(key in ('arms','response'))
                ax[k].plot(x.az_deg,x[key+'_mm'],ls=style,color=color,label=label)
            ax[1].plot(x.az_deg,x.increment_mm,color='#187660')
            for a in ax:
                a.set_ylim(bottom=0);a.grid(alpha=.25)
                a.set_xlim(0,360);a.set_xticks(np.arange(0,361,60))
                if not j:a.set_ylabel('Complex change (mm)')
            if i:ax[1].set_xlabel('Azimuth (deg)')
    fig.legend(handles=[*axes[0,0].lines,*axes[1,0].lines[:2]],loc='outside upper center',ncol=5,frameon=False)
    fig.savefig(HERE/'change.png',dpi=130)
    plt.close(fig)

def run(draw):
    data=[load(n) for n in [32,40,48,56]]
    z=data[-1]
    fields=['amp','bare','increment']
    timing=[];smooth=[];status=pd.DataFrame(dict(az_deg=CUT[0].ravel(),el_deg=CUT[1].ravel(),pol=CUT[2].ravel()))
    controls=np.stack([np.load(BASE/f'PO_REVIEW_9/R5/smooth_10_{p}.npz')['amp'] for p in (12,8)])
    for tag,a in zip(names,data):
        np.testing.assert_array_equal(a['root_ids'],z['root_ids'])
        assert a['frozen']==68 and a['root_edges']==264 and int(a['rule'][0])==2
        timing.append(dict(grid=tag,**{k:a[k].item() for k in ['target_n','intervals','panels','unknowns','cpu_s','wall_s','peak_MiB','disk_bytes']},
            rank_min=a['ranks'][:,1].min(),rank_max=a['ranks'][:,1].max(),test=a['ranks'][:,2].max(),condition=a['diag'][:,0].max(),
            residual=a['diag'][:,1].max(),symmetry=a['symmetry'].max()))
        diff=a['bare']/controls[0]
        x=status.copy()
        x['grid']=tag
        x['nominal_dBsm']=db(controls[0]).ravel()
        x['smooth_range_dB']=np.ptp(db(controls),axis=0).ravel()
        x['global_depth_dB']=(db(controls[0]).max(1,keepdims=True)-db(controls[0])).ravel()
        x['level_dBsm']=db(a['bare']).ravel()
        x['delta_dB']=20*np.log10(abs(diff)).ravel()
        x['phase_deg']=np.angle(diff,deg=True).ravel()
        smooth.append(x)
    results=[]
    for k in fields:
        x=table(names,data,k)
        for col in ['all_range_dB','last_range_dB','last_max_phase_deg','last_max_rel']:
            status[k+'_'+col]=x[col]
        results.append(x)
    status['all_three_fields']=(status[[k+'_last_range_dB' for k in fields]]<=.5).all(axis=1)
    status['all_three_amplitudes']=(status[[k+'_last_max_rel' for k in fields]]<=1-10**(-.5/20)).all(axis=1)
    status['full_only']=status.amp_last_range_dB<=.5
    status['bare_smooth_half']=abs(smooth[-1].delta_dB)<=.5
    d=pd.concat(results,ignore_index=True)
    changes=[];budgets=[]
    for i,j in [(0,1),(1,2),(2,3),(0,3),(1,3)]:
        changes.append(shifts(names[i],names[j],data[i],data[j]))
        budgets.append(budget(data[i],data[j],names[i],names[j]))
    y=pd.concat(changes,ignore_index=True)
    y['group']=np.where(y.el_deg==0,'broadside','oblique')
    y['depth_bin']=10*(y.amp_depth_dB//10)
    parts=pd.concat(budgets,ignore_index=True)
    area=status.assign(group=np.where(status.el_deg==0,'broadside','oblique'))
    cov=area.groupby(['group','pol']).agg(n=('az_deg','size'),full=('full_only','sum'),
        all_fields=('all_three_fields','sum'),complex_check=('all_three_amplitudes','sum'),
        bare_within_half=('bare_smooth_half','sum')).reset_index()
    for fn,x in [('levels.csv.gz',d),('summary.csv',bands(d,['field','GHz'])),
          ('depth.csv',bands(d,['field','depth_bin'])),('cuts.csv',bands(d,['field','el_deg','pol'])),
          ('timing.csv',pd.DataFrame(timing)),('smooth.csv.gz',pd.concat(smooth,ignore_index=True)),
          ('changes.csv.gz',y),('steps.csv',groups(y,['first','second','group'])),
          ('step_depth.csv',groups(y,['first','second','depth_bin'])),
          ('step_cuts.csv',groups(y,['first','second','el_deg','pol'])),('harmonics.csv.gz',parts),
          ('leaders.csv',parts[parts.leader].reset_index(drop=True)),('screen.csv',status),('coverage.csv',cov)]:
        saved(HERE,fn,x,draw)
    if draw:
        for k,label in zip(fields,['Complete','Bare','Fin increment']):
            plot(HERE/(k+'.png'),names,data,k,label)
            plot(HERE/(k+'_last.png'),names[1:],data[1:],k,label)
        graphic(y)
        print(cov.to_string(index=False))
    print('Verified all four complete surfaces, sector currents, roots, three fields and 2,160 paired changes.')
if __name__=='__main__':run('generate' in sys.argv[1:])
