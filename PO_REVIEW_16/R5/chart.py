"""Signed design differences with incorrect qualifying signs marked."""
from draw import frame,axes,finish,colors
def paired(path,d,keys):
    fig,ax=frame('Half taper  ·  10 GHz  ·  B minus A  ·  dots mark wrong signs on the two-grid selection')
    for i,el in enumerate([-60,0,60]):
        for j,pol in enumerate(['VV','HH']):
            top,bot=axes(ax,i,j,el,pol,'Change (dB)','Difference (dB)')
            v=d[(d.el_deg==el)&(d.pol==pol)]
            q=v[v.method==keys[0]]
            top.plot(q.az_deg,q.ref_dBsm,color='#162332',lw=1.9,label='F871')
            top.fill_between(q.az_deg,q.ref_dBsm,q.S24_dBsm,color='#a0afbf',alpha=.65)
            bot.axhspan(-3.,3.,color='#e4f1ee',alpha=.82,zorder=-3)
            for a in top,bot:a.axhline(0.,lw=.65,color='#61788f')
            for n,k in enumerate(keys):
                q=v[v.method==k]
                style=dict(color=colors[n],lw=1.2,ls=['--',':','-.','-','--'][n])
                if n==len(keys)-1:style.update(ls='-',lw=1.45,color='#00756a')
                top.plot(q.az_deg,q.level_dBsm,label=k,**style)
                bot.plot(q.az_deg,q.delta_dB,**style)
                bad=q[q.eligible&~q.right]
                bot.scatter(bad.az_deg,bad.delta_dB,s=13,c=style['color'],zorder=4)
    finish(fig,ax,path)
