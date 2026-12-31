"""Total levels and paired changes on both 10 GHz hulls."""
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent

def plot(t,name,component=False,change=False):
    fig,axes=plt.subplots(4,3,figsize=(15,10),layout='constrained',sharex=True,
                          gridspec_kw={'height_ratios':[1.25,1]*2})
    series=[('ogive_F871','Ogive F871','#b36125','-')]
    if not component:series.append(('held_F871','Cone bare + ogive increment','#378167','-.'))
    series.extend([('cone_S24','Cone S24','#9559ab','--'),('cone_F871','Cone F871','#1c3048','-')])
    field='B − A' if change else ('Bare' if name=='bare' else name[0]+(' increment' if component else ' total'))
    suffix='_change_dB' if change else '_dBsm'
    for col,el in enumerate([-60,0,60]):
        for pi,pol in enumerate(['VV','HH']):
            upper,lower=axes[2*pi:2*pi+2,col]
            q=t[(t.el_deg==el)&(t.pol==pol)].sort_values('az_deg')
            x=q.az_deg.to_numpy()
            ref=q['cone_F871'+suffix].to_numpy()
            upper.set_title(f'{field}    10 GHz    {pol}    {el}° elevation',fontsize=11)
            lower.axhspan(-3,3,color='#e8f4ef')
            for key,label,color,ls in series:
                y=q[key+suffix].to_numpy()
                upper.plot(x,y,c=color,ls=ls,label=label,lw=1.4)
                if key!='cone_F871':
                    lower.plot(x,y-ref,c=color,ls=ls,lw=1.25)
            if change:
                mask=q.flip_both
                upper.scatter(x[mask],ref[mask],s=28,marker='o',facecolor='#d34046',zorder=5,
                              edgecolor='white',lw=.5,label='Opposite signs on both span grids')
            for ax in [upper,lower]:
                if change or ax==lower:ax.axhline(0,c='#737f86',lw=.65)
                ax.set_xticks(np.arange(0,361,60))
                ax.set_xlim(-2,360)
                ax.tick_params(labelsize=8)
                ax.grid(alpha=.25)
                ax.ticklabel_format(useOffset=False)
            if not col:
                upper.set_ylabel('B − A (dB)' if change else 'Level (dBsm)')
                lower.set_ylabel('Minus cone F871 (dB)')
            if pi:lower.set_xlabel('Azimuth (deg)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=5,frameon=False,fontsize=10)
    fig.savefig(HERE/(name+'.png'),dpi=140)
    plt.close(fig)

def profile(data):
    from hull import stream,b
    fig=plt.figure(figsize=(13,6.2),layout='constrained')
    full,nose,fin=fig.subplot_mosaic([['all','all'],['nose','fin']],height_ratios=[1.,1.35]).values()
    inch=.0254
    styles=[('Ogive','#b36125','--'),('Cone','#1c3048','-')]
    old=stream.make(32,16,56)[0][0,:,[0,3]]
    new=data['A']['cone'][0]['meridian']
    for p,(label,color,ls) in zip([old,new],styles):
        path=np.vstack([p[0],p[1,-1:]])/inch
        z=path[:,2]
        r=np.linalg.norm(path[:,:2],axis=-1)
        for sign in (-1,1):full.plot(z,sign*r,c=color,ls=ls,lw=1.4)
        top=z>=72-1.e-9
        nose.plot(z[top],r[top],c=color,ls=ls,lw=1.6,label=label)
    for case,src,angle,color in [('A',stream.make,12.,'#377d70'),('B',b.make,19.,'#795c9e')]:
        model=src(32,16,56)
        # Project the first fin onto the radial plane through its center.
        q=model[2][:16*32].reshape(16,32,4,3)@b.rotation(-angle)/inch
        path=q[[0,0,15,15,0],[0,-1,-1,0,0],[0,3,2,1,0]]
        for sign in (-1,1):full.plot(path[:,2],sign*path[:,0],c=color,lw=1.5)
        fin.plot(path[:,2],path[:,0],c=color,lw=1.8,label=case)
    fin.plot([0,10],[8/3,4],lw=1.1,c='#1c3048')
    full.set_title('96 × 8 inch hull with alternate noses and fin sets')
    full.set_ylabel('Transverse (in)')
    full.set_aspect('equal',adjustable='box')
    full.set_xlim(-1,97)
    full.set_xticks(np.arange(0,97,12))
    for ax,title in [(nose,'Nose profile'),(fin,'Projected fin outlines')]:
        ax.set_title(title)
        ax.set_ylabel('Radius (in)')
        ax.set_xlabel('Station along +z (in)')
        ax.legend(frameon=False,ncol=2)
    for ax in [full,nose,fin]:ax.grid(alpha=.2)
    fig.savefig(HERE/'profile.png',dpi=140)
    plt.close(fig)

def phase_vectors(data):
    """Place both drawings on the same phase reference at a selected look."""
    idx=(3,2,0)
    fig,axes=plt.subplots(1,2,figsize=(13,7.4),sharey=True)
    fig.subplots_adjust(left=.065,right=.99,bottom=.11,top=.86,wspace=.10)
    scale=1000*np.exp(-1j*np.angle(data['A']['ogive'][0]['bare'][idx]))
    lookup={'A':'#117464','B':'#a14d23'}
    def xy(z):return (z.real,z.imag)
    def level(z):return 10*np.log10(4*np.pi*(abs(z)/1000)**2)
    def arrow(ax,z,w,c):
        ax.annotate('',xy(w),xytext=xy(z),arrowprops=dict(arrowstyle='-|>',lw=1.9,
                    color=c,mutation_scale=15,shrinkA=1,shrinkB=3))
    for axis,h in zip(axes,['ogive','cone']):
        bare=data['A'][h][0]['bare'][idx]*scale
        axis.set_aspect('equal')
        axis.set_xlim(-.65,7.35)
        axis.set_ylim(-2.95,5.1)
        axis.grid(alpha=.18)
        for radius in [2,3,4,5,6,7]:
            axis.add_artist(plt.Circle((0,0),radius,color='#84959c',fill=False,lw=.75,alpha=.4))
        arrow(axis,0j,bare,'#233e53')
        axis.scatter([0],[0],s=23,c='#233e53',zorder=4)
        axis.annotate('Bare',xy(bare),xytext=(1,-16),textcoords='offset points',ha='center',color='#233e53')
        axis.set_xlabel('Real field (mm)')
        for case,color in lookup.items():
            tip=data[case][h][0]['amp'][idx]*scale
            arrow(axis,bare,tip,color)
            axis.plot([0,tip.real],[0,tip.imag],color=color,lw=1.5,ls='--')
            axis.scatter(*xy(tip),s=40,c=color,zorder=4)
            axis.annotate(f'{case}   {level(tip):.2f} dBsm',xy(tip),xytext=(1,18 if h=='cone' and case=='A' else 11),
                          textcoords='offset points',ha='center',color=color,fontweight='bold')
            if h=='cone':
                held=data[case]['held'][0]['amp'][idx]*scale
                axis.scatter(*xy(held),s=52,facecolor='white',edgecolor=color,lw=1.6,zorder=5)
        value=lambda case:level(data[case][h][0]['amp'][idx]*scale)
        axis.set_title(f'{h.capitalize()}     B − A  {value("B")-value("A"):+.3f} dB',color='#233e53',fontsize=13,pad=9)
    axes[0].set_ylabel('Imaginary field (mm)')
    fig.suptitle('10 GHz   ·   15° azimuth   ·   +60° elevation   ·   VV   ·   F871',fontsize=15,color='#233e53')
    fig.savefig(HERE/'vectors.png',dpi=140)
    plt.close(fig)
