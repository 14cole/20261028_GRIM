"""Aggregate all look-level verification results, including exact sphere levels."""
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
D=Path(__file__).resolve().parent
x=pd.concat([pd.read_csv(D/(k+'_levels.csv')).assign(rule=k) for k in ('audit','graded')])
x['depth_from_dB']=x.depth_dB//10*10
x['over3']=abs(x.delta_dB)>3
x['over_half']=abs(x.delta_dB)>.5
x['abs_dB']=abs(x.delta_dB)
x.groupby(['control','GHz','n','M','rule','el_deg','pol','depth_from_dB']).agg(nlooks=('pol','size'),
    maximum=('abs_dB','max'),over_half=('over_half','sum'),over3=('over3','sum')).reset_index().to_csv(D/'audit_depth.csv',index=False)
for problem in ('sphere','dense'):
    for f in (3,5):
        fig,axes=plt.subplots(4,3,figsize=(13,8),sharex=True,layout='constrained')
        for i,el in enumerate([-60,0,60]):
            for j,pol in enumerate(['VV','HH']):
                a,b=axes[2*j:2*j+2,i]
                d=x[(x.control==problem)&(x.GHz==f)&(x.pol==pol)&(x.el_deg==el)]
                top=d[d.n==d.n.max()]
                base=top[top.rule=='graded']
                a.plot(base.az_deg,base.ref_dBsm,lw=3,color='#182e51',label='Series' if problem=='sphere' else 'Direct matrix')
                b.axhline(0,color='#182e51',lw=.8)
                for name,color,style in [('audit','#b55010','--'),('graded','#168567',':')]:
                    p=top[top.rule==name]
                    a.plot(p.az_deg,p.whole_dBsm,style,lw=1.8,color=color,label='Original rule' if name=='audit' else 'Graded rule')
                    b.plot(p.az_deg,p.delta_dB,style,lw=1.4,color=color)
                if j==0:a.set_title(f'{problem.capitalize()}    {f} GHz   {el}° elevation')
                if i==0:a.set_ylabel(pol+'   dBsm');b.set_ylabel('Signed difference (dB)')
                if j==1:b.set_xlabel('Azimuth (degrees)')
                for ax in (a,b):
                    ax.grid(alpha=.22);ax.set_xticks([0,15,30,45,60,75,85]);ax.ticklabel_format(useOffset=False,axis='y')
        fig.legend(*axes[0,0].get_legend_handles_labels(),loc='outside upper center',ncol=3,frameon=False)
        fig.savefig(D/f'{problem}_{f}.png',dpi=125)
        plt.close(fig)
