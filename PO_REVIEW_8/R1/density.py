"""Repeat the two C-series comparisons at 28, 40 and 64 sides."""
from evidence import *

def samples():
    q=read('levels')
    out=[]
    for n in (28,40,64):
        for key in ['C30','C53']:
            part=q[(q.group=='modal')&(q.case==key)]
            for j,el in enumerate(EL):
                r=part[part.el_deg==el]
                d=r[['case','GHz','az_deg','el_deg','pol','ref_dBsm','depth_dB','depth_from_dB','range_dB']].copy()
                d['sides']=n
                d['triangles']=6*n
                for mode in ['mid','new']:
                    if n==40:val=r[mode+'_dBsm']
                    else:val=db(npz(HERE/f'{mode}_sides.npz')[f'{key}_{n}'][:,j]).ravel()
                    d[mode+'_dBsm']=val
                    d[mode+'_dB']=d[mode+'_dBsm']-d.ref_dBsm
                out.append(d)
    return pd.concat(out,ignore_index=True)

def plot(d):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    for key,q in d.groupby('case'):
        fig,axes=plt.subplots(4,4,figsize=(16,8.3),sharex=True,gridspec_kw=dict(height_ratios=[1.5,1.,1.5,1.]))
        for j,(el,method) in enumerate([(e,m) for e in EL for m in ('mid','new')]):
            code='1790bfb6' if method=='mid' else '153e3a44'
            for k,pol in enumerate(['VV','HH']):
                a,b=axes[2*k:2*k+2,j]
                sub=q[(q.el_deg==el)&(q.pol==pol)]
                base=sub[sub.sides==40]
                a.plot(base.az_deg,base.ref_dBsm,lw=3,color='#192339',label='GHOST 24')
                b.axhspan(-3,3,color='#e1f2e8')
                for count,col,style in [(28,'#ba5524','--'),(40,'#743694',':'),(64,'#197264','-')]:
                    r=sub[sub.sides==count]
                    a.plot(r.az_deg,r[method+'_dBsm'],lw=1.5,color=col,ls=style,label=f'{count} sides')
                    b.plot(r.az_deg,r[method+'_dB'],lw=1.3,color=col,ls=style)
                if not k:a.set_title(f'{key}   /   {el:g}°   /   {code}',fontsize=10)
                if j==0:
                    a.set_ylabel(pol+'    dBsm')
                    b.set_ylabel('Δ dB')
                if k:b.set_xlabel('Azimuth (degrees)')
                for ax in (a,b):
                    ax.set_xlim(0,360)
                    ax.grid(alpha=.21)
                    ax.tick_params(labelsize=8)
                    ax.spines[['top','right']].set_visible(False)
                    ax.set_xticks(np.arange(0,361,60))
        fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',frameon=False,ncol=4)
        fig.subplots_adjust(top=.91,left=.055,bottom=.07,right=.98,wspace=.21,hspace=.26)
        fig.savefig(HERE/'plots'/f'density_{key}.png',dpi=115)
        plt.close(fig)

if __name__=='__main__':
    q=samples()
    q.to_csv(HERE/'density.csv',index=False)
    q['before']=q.mid_dB.abs()>3
    q['after']=q.new_dB.abs()>3
    q['gain']=q.before & ~q.after
    q['loss']=q.after & ~q.before
    for name,extras in [('density_summary',[]),('density_depth',['pol','depth_from_dB'])]:
        summary=q.groupby(['case','sides']+extras).agg(n=('before','size'),mid=('before','sum'),
                    new=('after','sum'),gain=('gain','sum'),loss=('loss','sum'))
        summary.to_csv(HERE/f'{name}.csv')
        if not extras:print(summary.to_string(),flush=True)
    plot(q)
