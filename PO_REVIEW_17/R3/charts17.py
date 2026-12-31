"""Render each sampled azimuth and retain physical units in both panels."""
from analyze17 import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

C=['#004864','#c05226','#7c487c','#1f897a']
F={'low':'9.9999','mid':'10','high':'10.0001','center':'10','offset':'10.000028'}
NAMES={'down':'−100 kHz','up':'+100 kHz','across':'Low to high','prior28':'Prior +28 kHz','order':'Q346 minus Q246'}

def canvas(title,upper,lower):
    fig,ax=plt.subplots(6,2,figsize=(13.6,14.9),sharex=True,height_ratios=[1.12,1]*3)
    fig.suptitle(title,size=15,y=.991)
    work=[]
    for i,el in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            a,b=ax[2*i:2*i+2,j]
            a.set_title(f'{el:+d}°  {pol}',loc='left',size=11,pad=4)
            for p,y in [(a,upper),(b,lower)]:
                p.set_xlim(0,360);p.set_xticks(range(0,361,45));p.grid(alpha=.16)
                p.set_ylabel(y);p.spines[['right','top']].set_visible(False)
            if i==2:b.set_xlabel('Azimuth (degrees)')
            work.append((a,b,el,pol))
    return fig,ax,work

def finish(fig,ax,path):
    fig.legend(*ax[0,0].get_legend_handles_labels(),loc="upper center",ncol=3 if path=="held" else 5,frameon=False,
               bbox_to_anchor=(.5,.975))
    fig.tight_layout(rect=[0,0,1,.955],h_pad=.7)
    fig.savefig(HERE/(path+'.png'),dpi=134)
    plt.close(fig)

def select(d,el,pol):
    return d[(d.el_deg==el)&(d.pol==pol)]

def pairplot(d,name,kind='total'):
    u,v=PAIR[name]
    order=name=='order'
    label1='Q246' if order else F[u]+' GHz'
    label2='Q346' if order else F[v]+' GHz'
    title=NAMES[name]+'  ·  '+('10 GHz' if order else 'drawing A')+'  ·  '+kind+'  ·  dashed minus solid'
    f,axes,work=canvas(title,'Level (dBsm)','Difference (dB)')
    s=d[(d.test==name)&(d.field==kind)]
    methods=['plain','w1'] if kind=='total' else ['plain']
    for a,b,el,pol in work:
        t=select(s,el,pol)
        b.axhline(0,color='#8294a0',lw=.7)
        for k,c in zip(methods,C):
            z=t[t.method==k]
            assert len(z)==72
            label=('Ordinary' if k=='plain' else 'Weight 1')+' · '
            a.plot(z.az_deg,z.ref_dBsm,color=c,lw=1.65,label=label+label1)
            a.plot(z.az_deg,z.level_dBsm,ls='--',color=c,lw=1.2,label=label+label2)
            b.plot(z.az_deg,z.signed_dB,color=c,lw=1.35)
        if max(abs(t.signed_dB))>=3:
            for y in (-3,3):b.axhline(y,ls=':',color='#516a77',lw=.8)
    finish(f,axes,name+('' if kind=='total' else '_'+kind))

def fitplot(d,run):
    title=f'Drawing A  ·  {F[run]} GHz  ·  fitted minus ordinary at the same frequency'
    f,axes,work=canvas(title,'Level (dBsm)','Difference (dB)')
    for a,b,el,pol in work:
        t=select(d[d.test=='fit_'+run],el,pol)
        z=t[t.method=='w1']
        a.plot(z.az_deg,z.ref_dBsm,color='#152d40',lw=1.8,label='Ordinary')
        b.axhline(0,color='#8294a0',lw=.7)
        for k,c,label,ls in zip(['w0.1','w10','half','w1'],C,
                                ['Weight 0.1','Weight 10','96 sites','Weight 1'],['--','-.',':','-']):
            z=t[t.method==k];assert len(z)==72
            a.plot(z.az_deg,z.level_dBsm,color=c,ls=ls,label=label,lw=1.2)
            b.plot(z.az_deg,z.signed_dB,color=c,ls=ls,lw=1.2)
        if max(abs(t.signed_dB))>=3:
            for y in (-3,3):b.axhline(y,ls=':',color='#516a77',lw=.8)
    finish(f,axes,'fit_'+run)

def interior(t):
    f,axes,work=canvas('Q246  ·  independent body and fin probes  ·  component RMS for unit incident field',
                        'Held body RMS','Held fin RMS')
    for a,b,el,pol in work:
        for ax,part in [(a,'held'),(b,'fin')]:
            for k,c in zip(['plain','w1'],C):
                for run,ls in zip(JOBS,['--','-',':']):
                    z=select(t[(t.method==k)&(t.partition==part)&(t.run==run)],el,pol)
                    assert len(z)==72
                    label=('Ordinary' if k=='plain' else 'Weight 1')+' · '+F[run]+' GHz'
                    ax.plot(z.az_deg,z.rms,ls=ls,color=c,lw=1.3,label=label)
            ax.set_yscale('log')
    finish(f,axes,'held')

def sector_plot(root,summary):
    rows=[(k,c) for k in ['down','up','across','prior28','order'] for c in ['plain','w1']]
    fig,(a,b)=plt.subplots(1,2,figsize=(12,6.2),sharey=True,gridspec_kw={'width_ratios':[1,1.4]})
    v=np.array([summary[(summary.test==k)&(summary.method==c)].iloc[0][[f'sector{j}' for j in range(4)]].to_numpy(float) for k,c in rows])
    ticks=np.arange(len(rows))
    labels=[NAMES[k]+('  ·  ordinary' if c=='plain' else '  ·  weight 1') for k,c in rows]
    for j,(name,color) in enumerate(zip(['0 (invariant)','1','2 (alternating)','3'],C)):
        b.barh(ticks,100*v[:,j],left=100*v[:,:j].sum(1),label=name,color=color,height=.65)
    for j,(kind,label,color) in enumerate([('plain','Ordinary',C[0]),('w1','Weight 1',C[1])]):
        x=100*np.array([summary[(summary.test==k)&(summary.method==kind)].iloc[0]['median'] for k,c in rows if c==kind])
        a.scatter(x,ticks[j::2],color=color,s=35,label=label)
    for ax in a,b:
        ax.grid(axis='x',alpha=.18);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False)
    a.set_xscale('log')
    a.set_yticks(ticks,labels);a.invert_yaxis()
    b.set_xlim(0,100)
    a.set_xlabel('Median change in complex root flux (%)')
    b.set_xlabel('Share of squared change in each sector (%)')
    fig.suptitle('Drawing A  ·  264 integrated fin-root fluxes  ·  four rotation sectors',size=15)
    fig.legend(*b.get_legend_handles_labels(),loc='upper center',ncol=4,frameon=False,bbox_to_anchor=(.5,.935))
    fig.tight_layout(rect=[0,0,1,.89])
    fig.savefig(HERE/'sectors.png',dpi=155);plt.close(fig)

def render(d,probes,root,summary):
    for test in PAIR:pairplot(d,test)
    for run in JOBS:fitplot(d,run)
    for test in ['across','prior28','order']:
        for kind in ['bare','increment']:pairplot(d,test,kind)
    interior(probes)
    sector_plot(root,summary)
