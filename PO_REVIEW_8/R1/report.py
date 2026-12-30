"""Generate all signed comparisons, depth tables and azimuth plots."""
import sys
from evidence import *

def print_tables(d):
    d.to_csv(HERE/'levels.csv',index=False)
    pieces=[]
    for mode in METHODS:
        q=d[['group','case','GHz','el_deg','bounce','held','pol','depth_from_dB','screened']].copy()
        q['method']=mode
        e=d[mode+'_dB'].abs()
        b=d['base_dB'].abs()
        u=d.mid_dB.abs()
        q['abs_dB']=e
        q['over3']=e>3
        q['over3_every']=d[mode+'_min_dB']>3
        q['over3_any']=d[mode+'_max_dB']>3
        q['gain']=(b>3)&(e<=3)
        q['loss']=(b<=3)&(e>3)
        q['gain_mid']=(u>3)&(e<=3)
        q['loss_mid']=(u<=3)&(e>3)
        q['worse']=e>b+1e-6
        q['changed']=(d[mode+'_dBsm']-d.base_dBsm).abs()>1e-6
        pieces.extend([q.assign(scope='all'),q[q.screened].assign(scope='screened')])
    stats=pd.concat(pieces,ignore_index=True)
    counters=['over3','over3_every','over3_any','gain','loss','gain_mid','loss_mid','worse','changed']
    for name,extra in [('totals',[]),('summary',['case','GHz']),('cuts',['case','GHz','el_deg','bounce','pol']),
                       ('hold',['held']),('depth',['depth_from_dB','pol'])]:
        table=stats.groupby(['group','scope','method']+extra).agg(
            n=('abs_dB','size'),median_dB=('abs_dB','median'),max_dB=('abs_dB','max'),
            **{k:(k,'sum') for k in counters})
        table.to_csv(HERE/(name+'.csv'))
    rows=[]
    for group,drawings,pref in [('original',LIPS,''),('thin',EXTRA,'extra_')]:
        for mode in ['base','mid','new']:
            z=npz(R7/f'{pref}new.npz') if mode=='base' else npz(HERE/f'{mode}_prior.npz')
            for case in drawings:
                for tag in ['one','auto']:
                    k=f'{case}_{tag}_'
                    row=dict(group=group,case=case,bounce=tag,mode=mode)
                    row.update({x:z[k+x].item() for x in ['GHz','el','triangles','cpu_s','wall_s',
                             'extra_cpu_s','peak_MiB','rim_mm','grouped_rim_mm']})
                    row['max_shift_dB']=abs(db(z[k+'amp'])-db(z[k+'batch'])).max()
                    rows.append(row)
    pd.DataFrame(rows).to_csv(HERE/'prior_cost.csv',index=False)

def curves(d):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    styles=dict(base=('#d07815','--','41aabfea'),mid=('#793ca1',':','1790bfb6'),
                new=('#067563','-','153e3a44'),union=('#516570','-.','One-solid PO'))
    folder=HERE/'plots'
    folder.mkdir(exist_ok=True)
    for (label,key),allrows in d.groupby(['group','case']):
        z=list(allrows.groupby(['el_deg','bounce'],sort=False))
        cols=len(z)
        fig,axes=plt.subplots(4,cols,squeeze=False,figsize=(6.2*cols,8.6),sharex=True,
               gridspec_kw=dict(height_ratios=[1.5,1.,1.5,1.]))
        reference={'modal':'GHOST 24','whole':'Whole EFIE'}.get(label,'One-solid PO')
        keep=METHODS if label in ('modal','whole') else METHODS[:3]
        for j,((el,bounce),sample) in enumerate(z):
            for k,pol in enumerate(['VV','HH']):
                q=sample[sample.pol==pol].sort_values('az_deg')
                a,b=axes[2*k:2*k+2,j]
                if not k:
                    a.set_title(f"{key}    /    {q.GHz.iloc[0]:g} GHz    /    {el:g}° elevation    /    {bounce} bounce"+('' if bounce=='one' else 's'),fontsize=10)
                a.plot(q.az_deg,q.ref_dBsm,color='#182c46',lw=3.2,label=reference)
                b.axhspan(-3.,3.,color='#dcf2e9')
                b.axhline(0.,color='#162d43',lw=.65)
                for tag in keep:
                    color,ls,name=styles[tag]
                    lw={'base':2.,'mid':1.9,'new':1.25,'union':1.2}[tag]
                    a.plot(q.az_deg,q[tag+'_dBsm'],color=color,ls=ls,lw=lw,label=name)
                    b.plot(q.az_deg,q[tag+'_dB'],color=color,ls=ls,lw=lw)
                unstable=q[~q.screened]
                a.scatter(unstable.az_deg,unstable.ref_dBsm,color='#7d1922',marker='x',s=17,zorder=5,label='Spread >0.5 dB')
                if not j:
                    a.set_ylabel(pol+'  dBsm')
                    b.set_ylabel('Δ dB')
                if k:b.set_xlabel('Azimuth (degrees)')
                for ax in (a,b):
                    ax.grid(alpha=.2)
                    ax.spines[['top','right']].set_visible(False)
                    ax.set_xticks(np.arange(0,361,60))
                    ax.set_xlim(0,360)
                    ax.tick_params(labelsize=8)
        fig.subplots_adjust(left=.09 if cols==1 else .065,right=.973,bottom=.065,top=.889,hspace=.24,wspace=.14)
        fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.51,.988),
                   fontsize=9,frameon=False,ncol=3 if cols==1 else 6)
        fig.savefig(folder/(label+'_'+key+'.png'),dpi=116)
        plt.close(fig)
        print(label,key,flush=True)

def rim_chart():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig,axs=plt.subplots(2,2,figsize=(11,6.8),sharex=True)
    for i,(name,style,color,label) in enumerate([('base','--','#d07815','41aabfea'),('mid',':','#793ca1','1790bfb6'),
            ('new','-','#067563','153e3a44'),('union','-.','#14293e','One-solid PO')]):
        d=read(name+'_rim')
        for j,(case,ax) in enumerate(zip(['X42','X28','B35','B40'],axs.ravel())):
            q=d[d.case==case]
            ax.plot(q.offset_mm,q.ratio,color=color,ls=style,lw=[2.7,2.,1.45,1.15][i],marker='o',ms=3,label=label)
            if i==0:
                ax.set_title(f'{case}    /    {q.GHz.iloc[0]:g} GHz')
                ax.spines[['top','right']].set_visible(False)
                ax.grid(alpha=.23)
                if j%2==0:ax.set_ylabel('Effective / full rim')
                if j>1:ax.set_xlabel('Upper radius minus lower at their ends (mm)')
    fig.subplots_adjust(top=.86,hspace=.30)
    fig.legend(*axs[0,0].get_legend_handles_labels(),loc='upper center',frameon=False,ncol=4)
    fig.savefig(HERE/'rims.png',dpi=128)
    plt.close(fig)

if __name__=='__main__':
    if '--early' in sys.argv:
        curves(pd.concat([*legacy(),*rounds(False),*slants()],ignore_index=True))
    else:
        z=complete()
        print_tables(z)
        if '--tables' not in sys.argv:
            curves(z[z.group=='modal'] if '--late' in sys.argv else z)
            rim_chart()
