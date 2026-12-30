import csv
from pathlib import Path
import numpy as np

root = Path(__file__).parent
rows = []
for scale in ['1.5','2']:
    def get(name):
        return np.genfromtxt(root/f'{name}-{scale}.csv',names=True,delimiter=',',encoding='utf8',dtype=None)
    for name in ['soak','busy','pixels']:
        if not (root/f'{name}-{scale}.csv').is_file():
            continue
        d = get(name)
        if name=='soak':
            print('minutes',scale,d['elapsed_s'][-1]/60)
            for minute in range(0,120,15):
                subset = d[(d['elapsed_s']>=60*minute)&(d['elapsed_s']<60*(minute+15))]
                if len(subset):
                    print(minute,'rss median,peak',np.median(subset['rss_MiB']),max(subset['rss_MiB']))
            keys = d['action']
        elif name=='busy':
            print(scale,'active',sum(d['queued']),'wrong label',sum(d['correct_name']==0))
            keys = np.where(d['kind'],'switch tab','switch row')
        else:
            print(scale,'pixels',sum(d['pixels']),'holes',sum(d['holes']))
            keys = np.where(d['cut'],'cut pixels','original pixels')
        for k in np.unique(keys):
            sub = d[keys==k]
            e = sub['max_db' if name=='pixels' else 'err_db' if name=='busy' else 'error_db']
            rows.append([scale,name,k,len(sub),np.max(e),sum(~np.isfinite(e)|(e>.1))])
with open(root/'summary.csv','w',newline='') as fp:
    w = csv.writer(fp,lineterminator='\n')
    w.writerow(['scale','test','action','count','max_db','bad'])
    w.writerows(rows)
import matplotlib.pyplot as plt
if all((root/f'soak-{s}.csv').is_file() for s in ('1.5','2')):
    fig,axes = plt.subplots(2,1,figsize=(10,5.6),layout='constrained',sharex=True)
    for scale,c in [('1.5','#057175'),('2','#ad472d')]:
        d = get('soak')
        axes[0].plot(d['elapsed_s']/60,d['rss_MiB'],lw=.75,alpha=.85,color=c,label=f'{100*float(scale):.0f}%')
        axes[1].scatter(d['elapsed_s']/60,d['seconds'],s=3,color=c,alpha=.55)
    axes[0].set(ylabel='Resident memory (MiB)',title='Offscreen plotting sessions at two scale factors')
    axes[0].legend(ncol=2,loc='lower right')
    axes[1].set(xlabel='Elapsed minutes',ylabel='Action duration (s)')
    for ax in axes:
        ax.grid(alpha=.15)
        ax.set_xlim(0,120)
    fig.savefig(root/'sessions.png',dpi=150)
