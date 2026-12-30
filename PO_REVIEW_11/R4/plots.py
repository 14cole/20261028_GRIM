"""Level, phase, signed difference and RMS response to changing quadrature."""
import numpy as np
import matplotlib.pyplot as plt
def lines(folder,L,frame,split=False):
    keys,labels=(['base','all','far','near','singular'],['Base','All three','Far','Near','Singular']) if split else (
                 ['base','polar','far','M4','M5'],['Far 2','Polar 3','Far 3','Far 4','Far 5'])
    heading='changes from 2/4/6 to 3/5/8, separately and together' if split else 'near 4 and singular 6'
    prefix='split' if split else 'level'
    fig,axes=plt.subplots(6,3,figsize=(14.2,10.8),layout='constrained',sharex=True)
    for i,pol in enumerate(['VV','HH']):
        for j,el in enumerate([-60,0,60]):
            s=frame[(frame.pol==pol)&(frame.el_deg==el)]
            ax,err,angle=axes[i*3:i*3+3,j]
            ax.set_title(f'{pol}   {el:+d}° elevation',fontsize=11)
            ax.plot(s.az_deg,s.ref_dBsm,color='#15283c',lw=2,label='GHOST')
            for a in [err,angle]:
                a.axhline(0,color='#15283c',lw=.9)
            colors=['#ac391a','#926600','#6547a7','#17786b','#0c58aa']
            for n,(key,label,style,color) in enumerate(zip(
                      keys,labels,
                      ['-','-.','--',':','-'],colors)):
                for a,field in zip([ax,err,angle],['dBsm','dB','deg']):
                    a.plot(s.az_deg,s[key+'_'+field],color=color,ls=style,lw=1.4,
                           marker=['o','v','^','s','D'][n],ms=3.5,markevery=(n*2,12),label=label)
            for a,lab in zip([ax,err,angle],['Level (dBsm)','Difference (dB)','Phase difference (°)']):
                a.set_xticks([0,90,180,270,360])
                a.ticklabel_format(axis='y',style='plain',useOffset=False)
                a.set_xlim(-1,360)
                a.grid(alpha=.2)
                if j==0:a.set_ylabel(lab)
            if i:angle.set_xlabel('Azimuth (degrees)')
    fig.legend(handles=axes[0,0].lines,ncol=6,loc='outside upper center',frameon=False,
               title=f'10 GHz bare hull    ·    {L} meridian intervals    ·    {heading}')
    fig.savefig(folder/f'{prefix}_{L}.png',dpi=132)
    plt.close(fig)

def shifts_plot(folder,mode,shift):
    fig,axes=plt.subplots(2,2,figsize=(11.2,7.3),layout='constrained')
    c=['#333d50','#b4491e','#087366','#7151a3','#987000']
    for j,L in enumerate([330,527]):
        t=shift[(shift.meridian==L)&(shift.start=='base')].set_index('end')
        order=['all','far','near','singular','polar']
        ax,lo=axes[:,j]
        values=t.loc[order,'rms_mm']
        ax.bar(['All three','Far','Near','Singular','Polar'],values,color=c,width=.68)
        ax.set_yscale('log')
        ax.set_ylim(1e-5,1e3)
        ax.set_title(f'{L} meridian intervals')
        for k,v in enumerate(values):
            ax.text(k,v*1.22,f'{v:.3g}',ha='center',va='bottom',size=9)
        if not j:
            ax.set_ylabel('Oblique field change (mm RMS)')
            lo.set_ylabel('By angular index (mm RMS)')
        sel=mode[mode.meridian==L]
        for i,(s,e,lab) in enumerate([('M2','M3','Far 2 → 3'),('M3','M4','Far 3 → 4'),
                                      ('M4','M5','Far 4 → 5'),('M2','polar','Polar 2 → 3')]):
            t=sel[(sel.start==s)&(sel.end==e)&(sel['index']<=21)]
            lo.semilogy(t['index'],t.rms_mm,color=c[i+1],marker='o',ms=3,lw=1.3,label=lab)
        lo.set_xlim(-.3,21.3)
        lo.set_xticks(range(0,22,3))
        lo.set_ylim(1.e-8,1.e3)
        lo.set_xlabel('Absolute angular index')
        ax.grid(axis='y',alpha=.23)
        lo.grid(alpha=.23)
    fig.legend(handles=axes[1,0].lines,ncol=4,loc='outside lower center',frameon=False)
    fig.savefig(folder/'orders.png',dpi=145)
    plt.close(fig)
