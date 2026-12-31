"""All azimuths for levels and differences. Separate plots for complex diagnostic."""
from draw import level,frame,axes,finish,colors
import numpy as np
from matplotlib import pyplot as plt

def draw(folder,lev,steps,c):
    for tag,f in [('low','9.9999'),('center','10.0000'),('high','10.0001')]:
        q=lev[lev.tag==tag]
        for which,group in [('place',['T8','T8c','T12']),('fine',['T12','L12','G12'])]:
            level(folder/(tag+'_'+which+'.png'),'Tapered A  ·  '+f+' GHz  ·  levels and errors against Q246',q,group,ref='Q246')
    for k in ['T8','T8c','T12','L12','G12']:
        fig,ax=frame('Tapered A  ·  '+k+'  ·  frequency changes relative to 10 GHz')
        for i,el in enumerate([-60,0,60]):
            for j,pol in enumerate(['VV','HH']):
                top,bot=axes(ax,i,j,el,pol,'Level (dBsm)','Difference (dB)')
                q=lev[(lev.el_deg==el)&(lev.pol==pol)&(lev.method==k)]
                u=steps[(steps.el_deg==el)&(steps.pol==pol)&(steps.method==k)]
                bot.axhspan(-3,3,color='#e0f1ed',alpha=.7)
                bot.axhline(0,color='#475063',lw=.7)
                for tag,col,lab in zip(['center','low','high'],['#112d49','#bb5410','#10736e'],['10 GHz','−100 kHz','+100 kHz']):
                    d=q[q.tag==tag];v=u[u.tag==tag]
                    top.plot(d.az_deg,d.level_dBsm,color=col,lw=1.25,label=lab)
                    if tag!='center':
                        bot.plot(v.az_deg,v.delta_dB,color=col,lw=1.2)
                        bot.plot(v.az_deg,v.reference_step_dB,color=col,lw=1.0,ls='--')
        finish(fig,ax,folder/(k+'_steps.png'))
    for tag in ['low','high']:
        fig,ax=plt.subplots(3,2,figsize=(12.5,9),sharex=True)
        for i,el in enumerate([-60,0,60]):
            for j,pol in enumerate(['VV','HH']):
                q=c[(c.el_deg==el)&(c.pol==pol)&(c.method=='T8')&(c.tag==tag)]
                a=ax[i,j];a.set_title(f'{el:+d}°  {pol}',loc='left',pad=3)
                for x,col in zip(['real','imag'],['#194f82','#ba5010']):
                    a.plot(q.az_deg,q['observed_'+x+'_m']*1.e3,color=col,label=x.title(),lw=1.5)
                    a.plot(q.az_deg,q['square_'+x+'_m']*1.e3,color=col,lw=1.0,ls='--',label=x.title()+' from frozen pattern')
                    t=q[~q.train]
                    a.scatter(t.az_deg,t['square_'+x+'_m']*1000,color=col,s=10)
                a.set_ylabel('Field change (mm)')
                a.grid(alpha=.18)
                a.set_xticks(np.arange(0,90,10))
                if i==2:a.set_xlabel('Azimuth (degrees)')
        title='−100 kHz' if tag=='low' else '+100 kHz'
        fig.suptitle('T8  ·  '+title+' relative to 10 GHz  ·  markers at held azimuths',y=.988)
        fig.legend(*ax[0,0].get_legend_handles_labels(),loc='upper center',bbox_to_anchor=(.5,.955),ncol=4,frameon=False)
        fig.tight_layout(rect=(0,0,1,.91))
        fig.savefig(folder/(tag+'_pattern.png'),dpi=138);plt.close(fig)
