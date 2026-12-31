"""Plot every level, including weak responses. Separate frequency and interior panels."""
from draw import frame,axes,finish,colors
from settings import SPACES,GHZ
import numpy as np

def figures(folder,case,d):
    v=d[d.variant.isin(['plain','W1'])]
    for tag,f in GHZ.items():
        g=v[v.tag==tag]
        for k in SPACES:
            x=g[g.method==k]
            fig,ax=frame(f'Drawing {case}  ·  {f:.4f} GHz  ·  {k}  ·  error against ordinary Q246')
            for i,el in enumerate([-60,0,60]):
                for j,pol in enumerate(['VV','HH']):
                    a,b=axes(ax,i,j,el,pol,'Level (dBsm)','Difference (dB)')
                    y=x[(x.el_deg==el)&(x.pol==pol)]
                    z=y[y.variant=='plain']
                    a.plot(z.az_deg,z.ref_dBsm,color='#172638',lw=1.9,label='Q246')
                    a.fill_between(z.az_deg,z.ref_dBsm,z.fit_dBsm,color='#98adc9',alpha=.5,label='Q246 to interior fit')
                    b.axhspan(-3,3,color='#e0f1ed');b.axhline(0,color='#788491',lw=.75)
                    for mode,c,style in [('plain','#b74c0d','--'),('W1','#007067','-')]:
                        t=y[y.variant==mode]
                        assert len(t)==72
                        a.plot(t.az_deg,t.level_dBsm,ls=style,lw=1.35,c=c,label=k+' '+mode)
                        b.plot(t.az_deg,t.delta_dB,ls=style,lw=1.25,c=c)
            finish(fig,ax,folder/(tag+'_'+k+'.png'))
        for var in ['plain','W1']:
            fig,ax=frame(f'Drawing {case}  ·  {f:.4f} GHz  ·  {var}  ·  held interior components relative to unit incident field')
            for i,el in enumerate([-60,0,60]):
                for j,pol in enumerate(['VV','HH']):
                    a,b=axes(ax,i,j,el,pol,'Body RMS','Fin RMS')
                    z=g[(g.el_deg==el)&(g.pol==pol)&(g.variant==var)]
                    for k,c in zip(SPACES,colors):
                        t=z[z.method==k]
                        for h,key in [(a,'body'),(b,'fin')]:
                            h.semilogy(t.az_deg,t[key],c=c,lw=1.2,label=k)
                    for h,key in [(a,'body'),(b,'fin')]:
                        h.semilogy(t.az_deg,t['ref_'+key],color='#152432',lw=1.4,ls='--',label='Q246')
            finish(fig,ax,folder/(tag+'_'+var+'_inside.png'))
