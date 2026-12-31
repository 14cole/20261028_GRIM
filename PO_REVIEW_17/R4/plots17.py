"""All azimuths for each pair, with separate interior diagnostics."""
import numpy as np
from analysis17 import P,TAGS,ZERO
from draw import frame,axes,finish,plt

STYLE={
    'T8':('#b1421c','-',1.35),'T8 zero':('#175899','-',1.3),
    'T8c':('#953664','--',1.2),'T12':('#c56111',':',1.6),
    'L12':('#1462a1','-.',1.24),'G12':('#168171','-',1.2),
    'F871':('#182433','-',1.7),'W1':('#697481','--',1.14)}

def line(a,x,y,k):
    c,s,w=STYLE[k]
    a.plot(x,y,color=c,ls=s,lw=w,label=k)

def levels(path,d,f,methods):
    title=f'Drawing A   ·   {f:.6g} GHz   ·   signed difference from F871'
    fig,ax=frame(title)
    for i,e in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            a,b=axes(ax,i,j,e,pol,'Level (dBsm)','Difference (dB)')
            b.axhspan(-3,3,color='#dbece8',alpha=.65)
            b.axhline(0,lw=.65,color='#4f697d')
            for k in methods:
                s=d[(d.el_deg==e)&(d.pol==pol)&(d.method==k)]
                assert len(s)==72
                line(a,s.az_deg,s.level_dBsm,k)
                if k!='F871':line(b,s.az_deg,s.delta_dB,k)
    finish(fig,ax,path)

def residual(path,d,f):
    title=f'Drawing A   ·   {f:.6g} GHz   ·   invariant interior electric field per component'
    fig,ax=frame(title)
    for i,e in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            a,b=axes(ax,i,j,e,pol,'Body RMS','Fin RMS')
            for k in ('F871','W1','T8',ZERO,'T12','G12'):
                s=d[(d.el_deg==e)&(d.pol==pol)&(d.method==k)]
                for y,q in [(a,s.body_rms),(b,s.fin_rms)]:
                    line(y,s.az_deg,q,k)
                    y.set_yscale('log')
    finish(fig,ax,path)

def prediction(path,t):
    fig,axes=plt.subplots(2,2,figsize=(10,9))
    fig.suptitle('Drawing A   ·   T8 interior change from 10 GHz   ·   held azimuths',size=14)
    t=t[t.held_column & (t.method=='T8')]
    for i,(name,part) in enumerate([('Body','body'),('Fin','fin')]):
        for j,(step,label) in enumerate([('down','−100 kHz'),('up','+100 kHz')]):
            ax=axes[i,j]
            s=t[(t['step']==step)&(t.part==part)]
            assert len(s)==54
            a=min(s.actual_rms.min(),s.predicted_rms.min())*.65
            b=max(s.actual_rms.max(),s.predicted_rms.max())*1.45
            ax.plot([a,b],[a,b],color='#697481',ls='--',lw=1)
            for p,c,marker in [('VV','#b1421c','o'),('HH','#175899','^')]:
                u=s[s.pol==p]
                ax.scatter(u.actual_rms,u.predicted_rms,marker=marker,c=c,s=24,alpha=.8,label=p)
            ax.set(xscale='log',yscale='log',xlim=(a,b),ylim=(a,b),aspect='equal')
            ax.spines[['top','right']].set_visible(False)
            ax.grid(alpha=.18)
            ax.set_title(f'{name}     {label}',loc='left',size=11)
            if i==1:ax.set_xlabel('Observed change, RMS')
            if j==0:ax.set_ylabel('Predicted change, RMS')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='upper center',ncol=2,
               bbox_to_anchor=(.5,.964),frameon=False)
    fig.tight_layout(rect=(0,0,1,.93))
    fig.savefig(path,dpi=145)
    plt.close(fig)

def profile(path,sites,surface):
    fig=plt.figure(figsize=(12,8.6))
    grid=fig.add_gridspec(2,2,width_ratios=[2,1],height_ratios=[1.45,1])
    a,b=fig.add_subplot(grid[0,0]),fig.add_subplot(grid[0,1])
    s=sites[sites.GHz==10]
    for ax,part,name,xlab in [(a,'body','Body','Axial station (m)'),(b,'fin','Fin','Site index')]:
        d=s[s.part==part]
        x=d.z_m if part=='body' else d['index']
        for k in ['T8',ZERO,'T12','G12','F871','W1']:
            key='zero_rms' if k==ZERO else k+'_rms'
            line(ax,x,d[key],k)
            ax.lines[-1].set_marker('o')
            ax.lines[-1].set_markersize(3.3)
        ax.set(yscale='log',xlabel=xlab,ylim=(.001,110.))
        ax.set_title(name,loc='left',size=12)
        ax.grid(alpha=.17)
    a.set_ylabel('Interior electric RMS')
    b.set_xticks(range(79,85))
    fig.legend(*a.get_legend_handles_labels(),loc='upper center',ncol=6,
               bbox_to_anchor=(.5,.962),frameon=False)
    c=fig.add_subplot(grid[1,:])
    s=surface[(surface.GHz==10)&(surface.source=='T8')]
    y=np.arange(len(s))
    for sign,col,key,name in [(-1,'#aab9c5','area_fraction','Band area'),
                               (1,'#b1421c','norm_squared_fraction','T8 weakest direction')]:
        values=100*s[key]
        bars=c.barh(y+sign*.18,values,height=.34,color=col,label=name)
        c.bar_label(bars,labels=[f'{v:.3g}%' for v in values],padding=4,fontsize=10)
    c.set_yticks(y,['Other wall','Wall contact','First fin strip','Other fin strips','Tip cap'])
    c.invert_yaxis()
    c.set(xlim=(0,100),xlabel='Share (%)')
    c.legend(loc='lower right',frameon=False)
    c.set_title('Carrier band   ·   area and integrated squared current density',loc='left',size=12)
    for ax in [a,b,c]:ax.spines[['top','right']].set_visible(False)
    fig.suptitle('Drawing A   ·   10 GHz   ·   interior fields and physical current distribution',size=15)
    fig.tight_layout(rect=(0,0,1,.91),h_pad=2.2)
    fig.savefig(path,dpi=150)
    plt.close(fig)

def draw(res,dest=P):
    prediction(dest/'prediction.png',res['transfer.csv.gz'])
    profile(dest/'profile.png',res['sites.csv'],res['surface.csv'])
    for tag,f in TAGS.items():
        d=res['levels.csv.gz']
        d=d[d.GHz==f]
        levels(dest/(tag+'.png'),d,f,['F871','W1','T8',ZERO])
        levels(dest/(tag+'_control.png'),d,f,['F871','T8c','T12','L12','G12'])
        residual(dest/(tag+'_probe.png'),d,f)
