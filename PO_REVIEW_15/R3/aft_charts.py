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
    series=[('taper_F871','Taper F871','#b36125','-')]
    if not component:series.append(('held_F871','Cylinder bare + taper increment','#378167','-.'))
    series.extend([('cylinder_S24','Cylinder S24','#9559ab','--'),('cylinder_F871','Cylinder F871','#1c3048','-')])
    field='B − A' if change else ('Bare' if name=='bare' else name[0]+(' increment' if component else ' total'))
    suffix='_change_dB' if change else '_dBsm'
    for col,el in enumerate([-60,0,60]):
        for pi,pol in enumerate(['VV','HH']):
            upper,lower=axes[2*pi:2*pi+2,col]
            q=t[(t.el_deg==el)&(t.pol==pol)].sort_values('az_deg')
            x=q.az_deg.to_numpy()
            ref=q['cylinder_F871'+suffix].to_numpy()
            upper.set_title(f'{field}    10 GHz    {pol}    {el}° elevation',fontsize=11)
            lower.axhspan(-3,3,color='#e8f4ef')
            for key,label,color,ls in series:
                y=q[key+suffix].to_numpy()
                upper.plot(x,y,c=color,ls=ls,label=label,lw=1.4)
                if key!='cylinder_F871':
                    lower.plot(x,y-ref,c=color,ls=ls,lw=1.25)
            if change:
                mask=q.flip_both
                upper.scatter(x[mask],ref[mask],s=28,marker='o',facecolor='#d34046',zorder=5,
                              edgecolor='white',lw=.5,label='Reversed on both grids')
                mask=mask&q.common
                upper.scatter(x[mask],ref[mask],s=58,marker='o',facecolor='none',zorder=6,
                              edgecolor='#922e41',lw=.9,label='Also passes common test')
            for ax in [upper,lower]:
                if change or ax==lower:ax.axhline(0,c='#737f86',lw=.65)
                ax.set_xticks(np.arange(0,361,60))
                ax.set_xlim(-2,360)
                ax.tick_params(labelsize=8)
                ax.grid(alpha=.25)
                ax.ticklabel_format(useOffset=False)
            if not col:
                upper.set_ylabel('B − A (dB)' if change else 'Level (dBsm)')
                lower.set_ylabel('Minus cylinder F871 (dB)')
            if pi:lower.set_xlabel('Azimuth (deg)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=5,frameon=False,fontsize=10)
    fig.savefig(HERE/(name+'.png'),dpi=140)
    plt.close(fig)


def profile():
    from hull import stream,b,make
    inch=.0254
    fig=plt.figure(figsize=(12.8,7.2),layout='constrained')
    full,first,second=fig.subplot_mosaic([['all','all'],['A','B']],height_ratios=[.8,1.3]).values()
    styles=[('Taper','#b36125','--'),('Cylinder','#1c3048','-')]
    for c,src,angle,ax in [('A',stream.make,12.,first),('B',b.make,19.,second)]:
        models=[src(32,16,56),make(c,32,16,56,False)]
        for model,(label,color,ls) in zip(models,styles):
            w=model[0][0,:,[0,3]]
            line=np.vstack([w[0],w[1,-1:]])/inch
            z=line[:,2]
            r=np.linalg.norm(line[:,:2],axis=-1)
            # Project one broad face into the radial plane halfway through its root.
            q=model[2][:16*32].reshape(16,32,4,3)@b.rotation(-angle)/inch
            edge=q[[0,0,15,15,0],[0,-1,-1,0,0],[0,3,2,1,0]]
            if c=='A':
                for sign in (-1,1):full.plot(z,sign*r,c=color,ls=ls,lw=1.7)
            sign=1 if c=='A' else -1
            full.plot(edge[:,2],sign*edge[:,0],c=color,ls=ls,lw=1.5)
            ax.plot(z,r,c=color,ls=ls,lw=1.1)
            ax.plot(edge[:,2],edge[:,0],c=color,ls=ls,lw=2.,label=label)
            ax.fill(edge[:,2],edge[:,0],color=color,alpha=.09)
        ax.set_title(f'Drawing {c}     ·     One fin in the radial plane')
        ax.set_aspect('equal',adjustable='box')
        ax.set_ylabel('Radius (in)')
        ax.set_xlabel('Station from aft end (in)')
        ax.set_xlim(-.3,11);ax.set_ylim(2.,8.1)
        ax.set_xticks(np.arange(0,11,2))
        ax.legend(frameon=False,loc='upper right')
    full.set_title('96 × 8 inch hulls     ·     A above the axis, B below')
    full.set_ylabel('Transverse (in)')
    full.set_aspect('equal',adjustable='box')
    full.set_xlim(-1,97);full.set_ylim(-8.3,8.3)
    full.set_xticks(np.arange(0,97,12))
    for ax in (full,first,second):ax.grid(alpha=.2)
    fig.savefig(HERE/'profile.png',dpi=140)
    plt.close(fig)

def vectors(data,pairs):
    """Place both drawings on a common complex reference at an oblique reversal."""
    pick=pairs[pairs.common & pairs.flip_both & (pairs.az_deg<90) & (pairs.el_deg!=0)]
    for flag in ['three_wider','wider','three_robust','robust','three_common']:
        if len(pick[pick[flag]]):
            pick=pick[pick[flag]]
            break
    if not len(pick):
        pick=pairs[pairs.common & (pairs.az_deg<90) & (pairs.el_deg!=0)]
    row=pick.loc[pick.taper_F871_departure_dB.abs().idxmax()]
    el=int(row.el_deg);az=int(row.az_deg);pol=row.pol
    idx=(az//5,[-60,0,60].index(el),['VV','HH'].index(pol))
    fig,axes=plt.subplots(1,2,figsize=(13.8,7.2),layout='constrained')
    scale=1000*np.exp(-1j*np.angle(data['A']['taper'][0]['bare'][idx]))
    colors={'A':'#19796b','B':'#ba521d'}
    def xy(z):return (z.real,z.imag)
    def level(z):return 10*np.log10(4*np.pi*(abs(z)/1000)**2)
    def arrow(ax,z,w,c):
        ax.annotate('',xy(w),xytext=xy(z),arrowprops=dict(arrowstyle='-|>',lw=1.9,
                    color=c,mutation_scale=15,shrinkA=1,shrinkB=3))
    values=np.array([data[c][h][0][k][idx]*scale for c in 'AB' for h in ['taper','cylinder']
                     for k in ['amp','bare']]+[data[c]['held'][0]['amp'][idx]*scale for c in 'AB']+[0j])
    pad=.22*max(np.ptp(values.real),np.ptp(values.imag))
    for ax,h in zip(axes,['taper','cylinder']):
        bare=data['A'][h][0]['bare'][idx]*scale
        ax.set_aspect('equal')
        ax.set_xlim(values.real.min()-pad,values.real.max()+pad)
        ax.set_ylim(values.imag.min()-pad,values.imag.max()+pad)
        ax.grid(alpha=.2)
        arrow(ax,0j,bare,'#233e53')
        ax.scatter([0],[0],s=22,c='#233e53',zorder=4)
        ax.annotate('Bare',xy(bare),xytext=(8,-12),textcoords='offset points',ha='left',color='#233e53')
        ax.set_ylabel('Imaginary field (mm)')
        ax.set_xlabel('Real field (mm)')
        for case,col in colors.items():
            tip=data[case][h][0]['amp'][idx]*scale
            arrow(ax,bare,tip,col)
            ax.plot([0,tip.real],[0,tip.imag],color=col,ls='--',lw=1.4)
            ax.scatter(*xy(tip),s=45,c=col,zorder=4,label=f'{case}    {level(tip):.3f} dBsm')
            if h=='cylinder':
                held=data[case]['held'][0]['amp'][idx]*scale
                ax.scatter(*xy(held),s=58,facecolor='white',edgecolor=col,lw=1.5,zorder=5,
                          label=f'{case}    Cylinder bare + taper increment')
        ax.set_title(f'{h.capitalize()}    ·    B − A   {row[h+"_F871_change_dB"]:+.3f} dB')
        ax.legend(frameon=False,loc='upper center',bbox_to_anchor=(.5,-.1),ncol=1)
    fig.suptitle(f'10 GHz    ·    {az}° azimuth    ·    {el:+d}° elevation    ·    {pol}    ·    F871',fontsize=14)
    fig.savefig(HERE/'vectors.png',dpi=140)
    plt.close(fig)

def traces(t):
    """Show the one independent 90° sector of the matched root diagnostics."""
    fig,axes=plt.subplots(4,3,figsize=(14.4,10.8),layout='constrained',sharex=True,sharey=True)
    for row,(c,p) in enumerate([('A','VV'),('A','HH'),('B','VV'),('B','HH')]):
        for col,el in enumerate([-60,0,60]):
            ax=axes[row,col]
            q=t[(t['case']==c)&(t.pol==p)&(t.el_deg==el)&(t.az_deg<90)]
            for h,g,k,label,color,style in [
                ('cylinder','F871','density_rel','Aft change','#192e46','-'),
                ('cylinder','F871','adjusted_rel','Aft, phase removed','#137d67','-'),
                ('cylinder','S24','adjusted_rel','Aft, phase removed, S24','#137d67','--'),
                ('cone','F871','density_rel','Nose change','#b36125','-'),
                ('cylinder','F871','cylinder_span_rel','Cylinder, span refinement','#9559ab',':')]:
                a=q[(q.second==h)&(q.grid==g)].sort_values('az_deg')
                assert len(a)==18
                ax.plot(a.az_deg,100*a[k],color=color,ls=style,label=label,lw=1.8)
            ax.set_title(f'{c}     {p}     {el}° elevation',fontsize=11)
            ax.grid(alpha=.25)
            ax.set_xticks([0,15,30,45,60,75,85])
            ax.set_xlim(-1,86)
            ax.set_ylim(bottom=0)
            if row==3:ax.set_xlabel('Azimuth (deg)')
            if col==0:ax.set_ylabel('Relative change (%)')
    fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside lower center',ncol=5,
               frameon=False,fontsize=10)
    fig.suptitle('10 GHz    ·    Mean current across each root edge    ·    Relative norm over 264 edges',fontsize=14)
    fig.savefig(HERE/'traces.png',dpi=140)
    plt.close(fig)
