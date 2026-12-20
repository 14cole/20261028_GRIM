"""Optional. Regenerate the two evidence figures with Matplotlib."""
import csv,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import numpy as np
import matplotlib.pyplot as plt
plt.rcParams.update({'font.size':11,'text.color':'#1e3551','axes.labelcolor':'#1e3551','xtick.color':'#41546c','ytick.color':'#41546c','axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'axes.spines.bottom':False})
d={(r['case'],r['mode']):r for r in csv.DictReader(open('fits.csv'))}
fig,ax=plt.subplots(figsize=(8,4.65),layout='constrained')
groups=[(688,0),(736,0),(800,0),(736,1),(736,3),(736,7)]
for i,(m,label,color,symbol) in enumerate([('base','Weighted','#677487','o'),('te','Sampling only','#b6591e','^'),('interface','Both, selected','#007769','D'),('half','Both, all','#385cbd','s')]):
    y=[]
    for n,seed in groups:
        ending=('t'+str(seed) if m=='interface' else 's'+str(seed) if seed or m=='te' else '')
        r=d['grain'+str(n)+ending,m]
        y.append(float(r['floor'])*1e11)
    ax.scatter(np.arange(6)+(i-1.5)*.165,y,c=color,s=58,label=label,marker=symbol,zorder=4)
ax.set_yscale('log')
ax.set_ylim(.18,16)
ax.set_yticks([.25,.5,1,2,5,10],['0.25','0.5','1','2','5','10'])
ax.axhspan(1.745329,16,facecolor='#fff2e5')
ax.axhline(1.745329,color='#923e17',linestyle='--',lw=1)
ax.text(-.34,11.55,'Above proposed 1.745 × 10⁻¹¹ limit',fontsize=10,color='#923e17')
ax.set_xticks(range(6),[str(n)+' panels\n'+('default' if not seed else 'seed '+str(seed)) for n,seed in groups])
ax.set_ylabel('Worst error relative to cut peak  (× 10⁻¹¹)')
ax.set_title('Below −80 dB, the choice of compression sample matters',loc='left',fontweight='bold',pad=11)
ax.legend(loc='upper center',bbox_to_anchor=(.5,-.14),ncol=4,frameon=False,fontsize=10,handletextpad=.25,columnspacing=.9)
ax.grid(axis='y',color='#ccd5de',lw=.55)
fig.savefig('contrast.png',dpi=175)
plt.close(fig)

t=list(csv.DictReader(open('timings.csv')))
fig,ax=plt.subplots(figsize=(8,4.3),layout='constrained')
for i,k in enumerate(['pec','dense','parallel','disjoint']):
    rec=next(r for r in t if r['profile']==k and r['arm']=='fast')
    get=lambda a:[json.load(open(f'bench/{k}-{a}-{j}.json')) for j in range(1,5)]
    x,y=get('base'),get('fast')
    for j,(measure,col,lab) in enumerate([('assembly','#006e65','Assembly'),('wall','#355ab9','Whole solve')]):
        val=float(rec[measure+'_delta'])
        def value(q):
            return q['seconds'] if measure=='wall' else q['stages'].get('hmatrix_assembly',q['stages']['operators'])
        pairs=[100*(value(b)/value(a)-1) for a,b in zip(x,y)]
        offset=-i+.14-j*.28
        ax.scatter(pairs,[offset]*4,ec=col,fc='white',s=32,lw=1)
        ax.scatter([val],[offset],color=col,s=78,marker='D',zorder=4,label=lab if not i else None)
ax.set_yticks([0,-1,-2,-3],['PEC · compressed · 1T','PEC · dense · 1T','Magnetic · 4T','Two bodies · 1T'])
ax.axvline(0,color='#95a4b3',lw=1)
ax.set_title('Monostatic time change across matched runs',loc='left',fontweight='bold',pad=12)
ax.grid(axis='x',color='#d8dee7',lw=.6)
ax.set_xlabel('Change from baseline (%)   ·   lower is faster')
ax.legend(loc='upper center',bbox_to_anchor=(.5,-.18),frameon=False,ncol=2)
ax.text(.5,-.36,'Open circles show individual pairs. Diamonds compare medians.',ha='center',fontsize=10,transform=ax.transAxes)
fig.savefig('paired.png',dpi=175,bbox_inches='tight',pad_inches=.16)
