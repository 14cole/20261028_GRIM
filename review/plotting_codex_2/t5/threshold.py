"""Summarize the first TESTED crossing, not an interpolated specification."""
from measure import *
import matplotlib.pyplot as plt

rows = list(csv.DictReader(open(OUT/'sweep.csv')))
fields = ['pixel','peak','cut_p90','mean','median','p90','maximum','raw_p90','added_p90']
groups = {}
for r in rows:
    name = r['name'].rstrip('01234')
    groups.setdefault(name,{}).setdefault(float(r['value']),[]).append(r)
summary = []
fig,axs = plt.subplots(5,2,figsize=(11,12),layout='constrained')
for (name,by_value),ax in zip(list(groups.items())[1:],axs.flat):
    v = np.array(list(by_value))
    unit = by_value[v[0]][0]['unit']
    label = dict(name=name,unit=unit)
    for k in fields:
        y = np.array([np.median([abs(float(r[k])) for r in rs]) for rs in by_value.values()])
        for goal in [1,3]:
            crossed = np.where(y>=goal-1e-5)[0]
            label[k+'_'+str(goal)] = v[crossed[0]] if len(crossed) else '—'
        if k in ('pixel','peak','cut_p90','mean','raw_p90'):
            ax.plot(v,y,'.-',lw=1.1,label=k.replace('_',' '))
    summary.append(label)
    ax.set_title(name.replace('_',' ')+' ('+unit+')')
    ax.axhline(3,color='.2',lw=.8,ls='--')
    ax.axhline(1,color='.4',lw=.6,ls=':')
    ax.set_ylim(-.2,8)
    if name in ('axis','distance','angle','support_drift'):
        ax.set_xscale('symlog',linthresh=.1)
    if name=='distance':
        ax.invert_xaxis()
fig.legend(*axs[0,0].get_legend_handles_labels(),loc='outside lower center',ncol=5)
fig.supylabel('Absolute error (dB), clipped at 8 dB')
fig.savefig(OUT/'levels.png',dpi=130)
save('first.csv',summary)
