"""Compare changes on exactly the same azimuths, elevations and polarizations."""
from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
HERE=Path(__file__).resolve().parent
keys=['az_deg','el_deg','pol']
rows=[]
for f in (3,5,10):
    t=pd.read_csv(HERE/f'levels_{f}.csv').set_index(keys)
    elec=t[[c for c in t if c.startswith('EFIE_')]]
    t['efie_only']=elec.max(axis=1)-elec.min(axis=1)<=.5
    t['all_grids']=t.all_range_dB<=.5
    assert ('CFIE_11' in t)==(f!=10)
    rows.append(t[['within_half','efie_only','all_grids','over_3','reference_dBsm','po','delta_dB','depth_dB','range_dB']].add_suffix(f'_{f}'))
d=pd.concat(rows,axis=1)
assert len(d)==288 and not d.isna().any().any()
d['paired']=d.within_half_3&d.within_half_5
d['magnitude_change']=abs(d.delta_dB_5)-abs(d.delta_dB_3)
d.to_csv(HERE/'matched.csv')
summaries=[]
for screen in ['within_half','efie_only','all_grids']:
    for freq in [(3,5),(3,5,10)]:
        x=d[d[[screen+'_'+str(f) for f in freq]].all(axis=1)]
        for name in ['both','VV','HH']:
            a=x if name=='both' else x[x.index.get_level_values('pol')==name]
            summaries.append(dict(screen=screen,include_10=10 in freq,pol=name,n=len(a),
                misses_3=int(a.over_3_3.sum()),misses_5=int(a.over_3_5.sum()),
                misses_10=int(a.over_3_10.sum()) if 10 in freq else '',
                gain=int((a.over_3_3&~a.over_3_5).sum()),loss=int((~a.over_3_3&a.over_3_5).sum()),
                smaller_error_5=int((a.magnitude_change<0).sum())))
counts=pd.DataFrame(summaries)
print(counts.to_string(index=False))
counts.to_csv(HERE/'matched_counts.csv',index=False)
fig,axes=plt.subplots(4,2,layout='constrained',figsize=(13,10),sharex=True)
for i,e in enumerate([0,15]):
    for j,p in enumerate(['VV','HH']):
        q=d.xs((e,p),level=['el_deg','pol'])
        top,bot=axes[i*2:i*2+2,j]
        top.set_title(f'{e}° elevation · {p} · {q.paired.sum()}/72 shared looks')
        for f,col in [(3,'#086276'),(5,'#ac491b')]:
            top.plot(q.index,q[f'reference_dBsm_{f}'],color=col,label=f'{f} GHz EFIE')
            top.plot(q.index,q[f'po_{f}'],color=col,ls='--',label=f'{f} GHz PO')
            bot.plot(q.index,q[f'delta_dB_{f}'],color=col,lw=1.1,alpha=.65)
            bot.scatter(q.index[q.paired],q.loc[q.paired,f'delta_dB_{f}'],color=col,s=24,zorder=5,label=f'{f} GHz shared')
        bot.axhspan(-3,3,color='#d8e6e2',zorder=-1)
        for ax in (top,bot):
            ax.set_xticks(range(0,361,60))
            ax.grid(alpha=.2)
        if not j:
            top.set_ylabel('RCS (dBsm)')
            bot.set_ylabel('PO − EFIE (dB)')
        if i:bot.set_xlabel('Azimuth (degrees)')
h1,l1=axes[0,0].get_legend_handles_labels()
h2,l2=axes[1,0].get_legend_handles_labels()
fig.legend(h1+h2,l1+l2,ncol=6,loc='outside upper center',frameon=False,fontsize=9)
fig.savefig(HERE/'matched.png',dpi=125)
plt.close(fig)
