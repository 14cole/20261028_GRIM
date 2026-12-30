"""D3. Synthetic briefing frames. From a fresh output directory run this script.
A toy aspect envelope with a broadside lobe, smaller nose and tail and ripples.
It is not a scattering calculation or a measured target. Sampled upper limit,
lower return preferred. Compare common looks in linear and log coordinates.
"""
from pathlib import Path
import math, statistics, csv
import numpy as np
import matplotlib as mpl
mpl.use("Agg")
from matplotlib import pyplot as plt
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':16,'axes.spines.top':False,
 'axes.spines.right':False,'axes.edgecolor':'#a4b4bd','xtick.color':'#294453',
 'ytick.color':'#294453','axes.labelcolor':'#142e40','text.color':'#142e40',
 'axes.axisbelow':True,'figure.dpi':108})
# One-degree half turn on a synthetic sounding rocket. Only reference values
# at exact sample centers are used, with endpoints 0 and 180 included.
x=np.arange(181)
def lobe(c,w):
    return np.exp(-0.5*((x-c)/w)**2)
a=-19 + 9*lobe(0,7)+14*lobe(180,8)+29*lobe(90,9)+1.25*(1-lobe(90,12))*np.sin(np.radians(24*x))**2
b=a-3.5*lobe(90,11)+2*lobe(32,6)
obs=b+1.4*lobe(18,8)-.8*lobe(90,10)+.25*np.sin(np.radians(12*x))
limit=4.
margin=limit-b
delta=b-a
err=obs-b
power=10**(b/10)
assert np.allclose(delta,10*np.log10(power/10**(a/10)))
assert np.allclose(margin,10*np.log10(10**(limit/10)/power))
assert not np.allclose(delta,-delta) and not np.allclose(margin,margin+.01)
assert np.argmax(b)==90 and np.isclose(b[90],6.5)
rows=[]
for start in range(0,180,30):
    last=start==150
    v=power[(x>=start)&(x<=start+30 if last else x<start+30)]
    db=10*np.log10([statistics.median(v),sorted(v)[math.ceil(.9*len(v))-1],max(v)])
    assert np.allclose(db,10*np.log10([np.median(v),np.quantile(v,.9,method='inverted_cdf'),v.max()]))
    rows.append([str(start)+'° to '+str(start+30)+'°',str(len(v)),*(f'{z:.1f}'.replace('-','−') for z in db)])
assert sum(float(row[-1].replace('−','-'))>limit for row in rows)==2
assert sum(int(row[1]) for row in rows)==len(x)
with open('synthetic.csv','w',newline='') as stream:
    writer=csv.writer(stream)
    writer.writerow(['azimuth_deg','A_dBsm','B_dBsm','synthetic_range_dBsm','limit_dBsm'])
    writer.writerows(zip(x,a,b,obs,np.full_like(x,limit)))
print('violations',x[margin<0],margin.min(),'residual',err.max(),x[err.argmax()],rows)
navy='#142e40'
blue='#075895'
orange='#ac3a12'
def page(title,sub):
    f=plt.figure(figsize=(40/3,7.5))
    f.text(.055,.925,title,fontsize=27,weight='bold',va='top')
    f.text(.055,.836,sub,fontsize=17,va='top')
    f.text(.055,.045,'Synthetic sounding rocket, 8 GHz VV, elevation 0°     /     181 looks at 1° intervals',fontsize=13,color='#435c69')
    return f
def graph(f,ylabel,ylim):
    ax=f.add_axes([.128,.215,.81,.435])
    ax.set(xlim=(0,180),xticks=np.arange(0,181,30),ylim=ylim,xlabel='Azimuth (degrees from the nose)',ylabel=ylabel)
    ax.grid(axis='y',color='#d5dee2')
    return ax
def finish(f,name):
    f.canvas.draw()
    for t in f.texts:
        bbox=t.get_window_extent()
        assert bbox.xmin>0 and bbox.xmax<f.bbox.xmax and bbox.ymin>0 and bbox.ymax<f.bbox.ymax
    f.savefig(name+'.png',metadata={'Software':'Synthetic briefing example'})
    plt.close(f)
def legend(ax):
    ax.legend(ncol=2,loc='lower left',bbox_to_anchor=(0,1.035),borderaxespad=0,frameon=False,handlelength=3)
f=page('Design B exceeds the limit by 2.5 dB at broadside',
       f'{sum(margin<0)} of 181 sampled angles exceed the upper limit. The margin equals the limit minus the return.')
ax=graph(f,'RCS (dBsm)',(-22,10))
ax.plot(x,b,color=blue,lw=2.8,label='Design B')
ax.axhline(limit,color=orange,lw=2.4,ls='--',label='Upper limit of 4 dBsm')
ax.plot(x[margin<0],b[margin<0],'o',color=orange,ms=6)
ax.annotate('6.5 dBsm at 90°',(90,6.5),(106,6.5),va='center',color=orange,arrowprops={'arrowstyle':'-','color':orange})
legend(ax)
finish(f,'margin')
f=page('Design B lowers the broadside return by 3.5 dB',
       'The return rises by 2.0 dB at 32°. The largest gap between the simulated range data and B is %.1f dB.'%max(abs(err)))
ax=graph(f,'Difference (dB)',(-4,2.75))
ax.plot(x,delta,color=blue,lw=3,label='Design B minus design A')
ax.plot(x,err,color=orange,lw=2.5,ls='--',label='Simulated range data minus B')
ax.axhline(0,color=navy,lw=1.)
legend(ax)
finish(f,'difference')
f=page('Two sectors exceed the 4 dBsm limit',
       'Design B in dBsm. Each sector excludes its upper edge except at 180°.')
ax=f.add_axes([.055,.16,.89,.57])
ax.axis('off')
table=ax.table(cellText=rows,colLabels=['Azimuth','Looks','Median¹','P90²','Maximum'],cellLoc='right',colLoc='right',
               colWidths=[.30,.13,.18,.17,.22],edges='B',bbox=(0,0,1,1))
table.auto_set_font_size(False)
table.set_fontsize(18)
for (i,j),c in table.get_celld().items():
    c.set_edgecolor('#bbcbd1' if i else navy)
    if not j:c.get_text().set_ha('left')
    if i==0 or i in (3,4):c.get_text().set_weight('bold')
    if i in (3,4):c.get_text().set_color(orange)
f.text(.055,.105,'¹ Median of linear powers converted to dBsm.   ² Nearest rank with equal weight per look.',fontsize=13)
finish(f,'sectors')
