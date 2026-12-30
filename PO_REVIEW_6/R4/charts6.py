"""Plot the sampled azimuths without angular or polarization averages."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from constants import *
HERE=Path(__file__).resolve().parent

def grid(out,title,columns,lines,limit=True):
    fig,ax=plt.subplots(4,len(columns),sharex=True,figsize=(3.5*len(columns),8.5),layout='constrained',
                           gridspec_kw=dict(height_ratios=[1.6,1,1.6,1]))
    for i,(header,frame) in enumerate(columns):
        ax[0,i].set_title(header,fontsize=10)
        for j,pol in enumerate(('VV','HH')):
            hi,lo=ax[2*j:2*j+2,i]
            if limit:lo.axhspan(-3,3,color='#e2f1e8')
            for label,method,test,color,ls,marker in lines:
                q=frame[(frame.test==test)&(frame.method==method)&(frame.pol==pol)].sort_values('az_deg')
                if len(q)!=len(AZ):raise ValueError((header,method,test,len(q)))
                kw=dict(c=color,ls=ls,marker=marker,ms=4,lw=1.1,label=label)
                if method==lines[0][1] and test==lines[0][2]:
                    hi.plot(q.az_deg,q.ref_dBsm,c='#142e49',lw=2.5,label='Original')
                hi.plot(q.az_deg,q.trial_dBsm,**kw)
                lo.plot(q.az_deg,q.delta_dB,**kw)
            if not i:hi.set_ylabel(pol+'   dBsm');lo.set_ylabel('Δ dB')
            if j:lo.set_xlabel('Base azimuth   (degrees)')
            for a in (hi,lo):
                a.set_xlim(0,220)
                a.set_xticks([0,40,80,120,160,200])
                a.grid(alpha=.25)
                a.spines[['top','right']].set_visible(False)
    fig.legend(*ax[0,0].get_legend_handles_labels(),loc='outside lower center',frameon=False,ncol=5)
    fig.suptitle(title,fontsize=12)
    fig.savefig(HERE/'plots'/out,dpi=107)
    plt.close(fig)

def charts(data):
    (HERE/'plots').mkdir(exist_ok=True)
    for i,g in data.groupby('case'):
        grid(f'case_{i}.png',f'{i}   /   {g.family.iat[0]}   /   {g.triangles.iat[0]} triangles   /   13° elevation',
              [(f'{f:g} GHz',g[g.GHz==f]) for f in F],[
                ('Mirror','stock','mirror','#bd481d','--','o'),
                ('Turn','stock','turn','#107761',':','s'),
                ('Scale','stock','scale','#6a389a',':','+')])
    for i,g in data[data.method.isin(['quartered','validation'])].groupby('case'):
        mode=g.method.iat[0]
        grid(f'variant_{i}.png',f'{i}   /   diameter, separate rays, quartered ties   /   13° elevation',
              [(f'{f:g} GHz',g[g.GHz==f]) for f in F],[
                ('Mirror',mode,'mirror','#bd481d','--','o'),
                ('Turn',mode,'turn','#107761',':','s')])
    for test in ('mirror','turn'):
        frame=data[data.GHz==10]
        # Show each variant against its own base case and distinguish that reference explicitly.
        fig,ax=plt.subplots(4,4,sharex=True,figsize=(14,8.5),layout='constrained',
                           gridspec_kw=dict(height_ratios=[1.6,1,1.6,1]))
        for i,num in enumerate((39,78,1043,1089)):
            g=frame[(frame.case==num)&(frame.test==test)]
            ax[0,i].set_title(f'{num}   /   {test}   /   10 GHz')
            for j,pol in enumerate(('VV','HH')):
                hi,lo=ax[2*j:2*j+2,i]
                lo.axhspan(-3,3,color='#e2f1e8')
                for mode,color,mark in [('stock','#152e49','o'),('diameter','#a44b0e','^'),
                                        ('separate','#544096','+'),('both','#116e55','s'),('quartered','#977300','x')]:
                    q=g[(g.method==mode)&(g.pol==pol)].sort_values('az_deg')
                    hi.plot(q.az_deg,q.ref_dBsm,c=color,lw=.85,ls='--')
                    hi.plot(q.az_deg,q.trial_dBsm,c=color,lw=1.1,marker=mark,ms=3,label=mode)
                    lo.plot(q.az_deg,q.delta_dB,c=color,lw=1.1,marker=mark,ms=3,label=mode)
                if not i:hi.set_ylabel(pol+'   dBsm');lo.set_ylabel('Δ dB')
                if j:lo.set_xlabel('Base azimuth   (degrees)')
                for a in (hi,lo):
                    a.set_xlim(0,220)
                    a.set_xticks([0,40,80,120,160,200])
                    a.grid(alpha=.25)
                    a.spines[['top','right']].set_visible(False)
        fig.legend(*ax[0,0].get_legend_handles_labels(),loc='outside lower center',frameon=False,ncol=5)
        fig.suptitle('13° elevation   /   dashed original, solid transformed   /   each change uses its own original',fontsize=12)
        fig.savefig(HERE/'plots'/f'{test}.png',dpi=107)
        plt.close(fig)
    q=data[(data.test=='duality')&(data.method=='stock')]
    num=q.loc[q.absolute_dB.idxmax(),'case']
    grid('duality.png',f'Duality   /   case {num}   /   13° elevation',
        [(f'{f:g} GHz',q[(q.case==num)&(q.GHz==f)]) for f in F],
        [('Reciprocal and swapped','stock','duality','#107761','--','o')],False)
