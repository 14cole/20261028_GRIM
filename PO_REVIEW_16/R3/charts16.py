"""Per-cut level comparisons, signed design differences and complex root checks."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from half import HERE

COL={'half':'#102e42','fit':'#964796','taper':'#b44b13','cylinder':'#006b82',
     'level_mean':'#ad4515','field_mean':'#075f8b','known_increment':'#067646','known_bare':'#ba420e'}
LABEL={'half':'Half taper','fit':'Weight 1','taper':'Full taper','cylinder':'Cylinder',
       'level_mean':'Mean in dB','field_mean':'Mean complex return',
       'known_bare':'Known bare hull','known_increment':'Known fin increment'}
LS={'half':'-','fit':'-','cylinder':'--','taper':'-.','level_mean':'--','field_mean':'-.',
    'known_bare':'--','known_increment':'-.'}
def format_axis(ax,label,bottom):
    ax.spines[['top','right']].set_visible(False)
    ax.set_ylabel(label)
    ax.grid(alpha=.16)
    ax.set_xlim(0,360)
    ax.set_xticks(np.arange(0,361,45))
    if bottom:ax.set_xlabel('Azimuth (degrees)')
def finish(fig,axes,caption,name):
    fig.suptitle(caption,y=.991,size=15)
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',frameon=False,
               ncol=5,bbox_to_anchor=(.5,.972))
    fig.tight_layout(rect=(0,0,1,.95),h_pad=.75,w_pad=1.25)
    fig.savefig(HERE/(name+'.png'),dpi=135)
    plt.close(fig)
def display(d,name,caption,method='hull',design=False):
    fig,axes=plt.subplots(6,2,figsize=(13,14),height_ratios=[1.25,1]*3,sharex=True)
    key='_change_dB' if design else '_dBsm'
    field='B − A (dB)' if design else 'Level (dBsm)'
    for i,el in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            top,bot=axes[i*2:i*2+2,j]
            s=d[(d.el_deg==el)&(d.pol==pol)]
            assert len(s)==72
            az=s.az_deg
            ref=s['half_F871'+key]
            top.set_title(f'{el:+d}°    {pol}',loc='left',size=11)
            if method=='span':
                for h in ('half','fit'):
                    u=s[h+'_F871'+key]
                    v=s[h+'_S24'+key]
                    top.plot(az,u,color=COL[h],lw=1.4,label=LABEL[h]+' at 16')
                    top.plot(az,v,color=COL[h],lw=1.1,ls='--',label=LABEL[h]+' at 24')
                    bot.plot(az,v-u,color=COL[h],lw=1.4)
                delta='24 − 16 (dB)'
            else:
                top.fill_between(az,ref,s['half_S24'+key],color='#93afbf',alpha=.6)
                top.plot(az,ref,color=COL['half'],lw=1.6,label=LABEL['half'])
                other={'hull':('taper','cylinder'),'mean':('level_mean','field_mean'),
                       'split':('known_bare','known_increment')}
                for h in other[method]:
                    v=s[h+'_F871'+key]
                    top.plot(az,v,color=COL[h],lw=1.2,ls=LS[h],label=LABEL[h])
                    bot.plot(az,v-ref,color=COL[h],lw=1.2,ls=LS[h])
                if design and method=='hull':
                    q=s[s.three_eligible&s.ends_wrong]
                    top.scatter(q.az_deg,q.half_F871_change_dB,s=44,facecolors='none',
                                edgecolors='#cc3267',linewidth=1.3,zorder=6)
                delta='Minus half (dB)'
            bot.axhline(0,lw=.6,color='#586679')
            limit=.5 if method=='span' else 3.
            lo,hi=bot.get_ylim()
            for t in (-limit,limit):
                if lo<t<hi:bot.axhline(t,color='#c33d39',lw=.75,ls=':')
            if design:top.axhline(0,color='#506573',lw=.6)
            format_axis(top,field,False)
            format_axis(bot,delta,i==2)
    finish(fig,axes,caption,name)
def fixed(d,name,caption,design=False):
    fig,axes=plt.subplots(6,2,figsize=(13,14),height_ratios=[1.25,1]*3,sharex=True)
    key='_change_dB' if design else '_dBsm'
    for i,el in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            top,bot=axes[i*2:i*2+2,j]
            s=d[(d.el_deg==el)&(d.pol==pol)]
            top.set_title(f'{el:+d}°    {pol}',loc='left',size=11)
            for g,n,col in [('F871',16,'#102e42'),('S24',24,'#964796')]:
                r=s['half_'+g+key];f=s['fit_'+g+key]
                top.plot(s.az_deg,r,color=col,label=f'Plain at {n}',lw=1.45)
                top.plot(s.az_deg,f,color=col,label=f'Weight 1 at {n}',lw=1.1,ls='--')
                bot.plot(s.az_deg,f-r,color=col,lw=1.25)
            bot.axhline(0,lw=.6,color='#586679')
            format_axis(top,'B − A (dB)' if design else 'Level (dBsm)',False)
            format_axis(bot,'Fit − plain (dB)',i==2)
    finish(fig,axes,caption,name)
def trace(roots):
    fig,axes=plt.subplots(6,2,figsize=(13,14),sharex=True)
    for i,el in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            for k,case in enumerate('AB'):
                ax=axes[2*i+k,j]
                ax.set_title(f'{case}    {el:+d}°    {pol}',loc='left',size=11)
                for h in ['taper','cylinder','half','fit']:
                    d=roots[(roots.case==case)&(roots.el_deg==el)&(roots.pol==pol)&(roots.method==h)]
                    ax.plot(d.az_deg,100*d.relative,color=COL[h],ls=LS[h],lw=1.35,label=LABEL[h])
                ax.axhline(10,color='#b74f62',ls=':',lw=.9)
                ax.set_ylim(bottom=0)
                format_axis(ax,'Root change (%)',i==2 and k==1)
    finish(fig,axes,'10 GHz  ·  change of the 264 complex root fluxes from 16 to 24 span cells','roots')
def overview(p):
    from controls import cylinder,model
    hulls=['taper','half','cylinder']
    fig,axes=plt.subplots(2,2,figsize=(12.8,8.0),layout='constrained')
    fig.suptitle('10 GHz  ·  matched geometry and fin design differences',size=16)
    for i,(case,key,angle) in enumerate([('A','standard',12),('B','swept',19)]):
        ax=axes[0,i]
        old=model.vehicle(key)
        new=np.load(HERE/(case+'_F871.npz'))
        tube=cylinder.make(case,32,16,56,False)
        pairs=[(old[0][0,:,[0,3]],old[2]),(new['meridian'],new['arm']),
               (tube[0][0,:,[0,3]],tube[2])]
        for h,(wall,arm) in zip(hulls,pairs):
            line=np.vstack([wall[0],wall[1,-1:]])*1000
            x=arm[:16*32].reshape(16,32,4,3)@model.drawing.rotation(-angle)*1000
            path=x[[0,0,15,15,0],[0,-1,-1,0,0],[0,3,2,1,0]]
            ax.plot(line[:,2],np.linalg.norm(line[:,:2],axis=-1),color=COL[h],ls=LS[h],lw=1.35)
            ax.plot(path[:,2],path[:,0],color=COL[h],ls=LS[h],lw=1.85,label=LABEL[h])
            ax.fill(path[:,2],path[:,0],color=COL[h],alpha=.065)
        ax.set_aspect('equal',adjustable='box')
        ax.set_xlim(-5,270)
        ax.set_ylim(55,203)
        ax.set_xlabel('Station from aft end (mm)')
        ax.set_ylabel('Radial projection (mm)')
        ax.set_title(f'{case}   ·   one broad face and the hull',loc='left')
        ax.legend(frameon=False,loc='upper right',fontsize=9)
    for i,label in enumerate(['Broadside','Oblique']):
        ax=axes[1,i]
        d=p[(p.region==label.lower())&p.three_eligible&(p.az_deg<90)]
        ax.axhline(0,color='#162735',lw=.9)
        for key,shade,title in [(0,'#bcc8d1','Opposing endpoints'),
                                (1,'#197266','Same order throughout'),(2,'#b11658','Middle reverses')]:
            g=d[d.ends_agree.astype(int)+d.ends_wrong.astype(int)==key]
            if len(g)==0:continue
            y=g[[h+'_F871_change_dB' for h in hulls]].to_numpy()
            ax.plot([0,1,2],y.T,lw=1.6 if key==2 else 1,color=shade,
                    marker='o',markersize=4 if key==2 else 2.8,alpha=1 if key==2 else .75)
            ax.plot([],[],lw=2,color=shade,label=f'{title} ({len(g)})')
        ax.set_xticks([0,1,2],[LABEL[h] for h in hulls])
        ax.set_xlim(-.1,2.1)
        ax.set_ylabel('B − A (dB)')
        ax.set_title(f'{label}   ·   {len(d)} distinct eligible comparisons',loc='left')
        ax.legend(frameon=False,fontsize=9,ncol=2,loc='upper center',bbox_to_anchor=(.5,-.11))
    for ax in axes.ravel():
        ax.spines[['top','right']].set_visible(False)
        ax.grid(alpha=.17)
    fig.savefig(HERE/'transfer.png',dpi=145)
    plt.close(fig)
def draw(d,p,roots):
    overview(p)
    for case in 'AB':
        title=case+' at 10 GHz  ·  '
        a=d[d.case==case]
        for key,label in [('amp','Total'),('increment','Fin increment'),('bare','Bare hull')]:
            if case=='B' and key=='bare':continue
            display(a[a.field==key],case+'_'+key,title+label+' at 16 span cells')
        y=a[a.field=='amp']
        display(y,case+'_mean',title+'Endpoint means against the half taper','mean')
        display(y,case+'_split',title+'Replacing one part of the complex mean with its half-taper value','split')
        display(y,case+'_span',title+'Half taper  ·  effect of changing the span grid','span')
        fixed(y,case+'_fit',title+'Half taper  ·  effect of fitting 192 interior sites')
    display(p,'change','10 GHz  ·  design changes at 16 span cells',design=True)
    display(p,'change_mean','10 GHz  ·  design changes inferred from endpoint means','mean',True)
    display(p,'change_split','10 GHz  ·  design changes when one part of the complex mean is known','split',True)
    display(p,'change_span','10 GHz  ·  design changes on the two span grids','span',True)
    fixed(p,'change_fit','10 GHz  ·  effect of fitting the body on design changes',True)
    trace(roots)
