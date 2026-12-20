"""Aggregate worker intervals, including retries in the worker. Draw offline SVG, no script or external assets."""
import csv
from pathlib import Path
from html import escape
from math import ceil
root=Path('tables')
def read(name):
    with (root/(name+'.csv')).open() as f:return list(csv.DictReader(f))
runs=read('sweeps')
jobs=read('frequencies')
selected=[next(s for s in runs if s['case']=='air' and s['arm']==name) for name in ['both','main','main2','both2','native']]
limit=ceil(max(float(s['wall']) for s in selected)/100)*100
scale=928/limit
svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="1225" viewBox="0 0 1060 1225">',
     '<title>Airfoil worker occupancy for five full sweeps</title>',
     '<desc>Each colored block is one frequency on a worker. White gaps between jobs are time without an assigned frequency.</desc>',
     '<rect width="1060" height="1225" fill="#f8fafc"/>']
def text(x,y,v,size=15,c='#1e293b',bold=False,anchor='start'):
    svg.append(f'<text x="{x:.2f}" y="{y:.2f}" font-family="system-ui,sans-serif" font-size="{size}" font-weight="{650 if bold else 440}" text-anchor="{anchor}" fill="{c}">{escape(v)}</text>')
def rect(x,y,w,h,c,desc='',r=3):
    svg.append(f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{r}" fill="{c}"><title>{escape(desc)}</title></rect>')
def line(x,y,x2,y2,c,w=1):
    svg.append(f'<path d="M{x:.2f} {y}L{x2:.2f} {y2}" stroke="{c}" stroke-width="{w}"/>')
colors=['#155e75','#0e806f','#b45309']
text(28,39,'Airfoil   /   1–10 GHz',28,bold=True)
text(28,68,'One block per frequency. Labels show GHz. All sweeps have the same four-core limit.',17)
for x,c,label in zip([28,270,454],colors,['Hierarchical solve','Dense LU','Worker retried a solve']):
    rect(x,89,21,16,c)
    text(x+29,103,label)
text(1028,103,'Elapsed seconds',15,anchor='end')
for i,s in enumerate(selected):
    y=144+i*206
    name=s['arm']
    text(28,y,{'both':'Native prototype + scheduler','main':'Main · first run','main2':'Main · repeat','both2':'Integrated native + scheduler','native':'Integrated native only'}[name],19,bold=True)
    text(1028,y,'%.1f s   ·   %.2f GiB sampled peak RSS'%(float(s['wall']),float(s['rss_mib'])/1024),17,anchor='end')
    for k in range(4):
        text(30,y+37+32*k,'Lane '+str(k+1),14)
        rect(100,y+17+32*k,928,26,'#e2e8f0')
    for j in range(0,limit+1,100):
        x=100+j*scale
        line(x,y+15,x,y+145,'#bbcbd9')
        text(x,y+166,str(j),14,anchor='middle')
    available=[0.]*4
    for a in sorted((a for a in jobs if a['arm']==name and a['case']=='air'),key=lambda r:float(r['start'])):
        start,end=float(a['start']),float(a['end'])
        lane=next(k for k in range(4) if available[k]<=start)
        available[lane]=end
        assert int(a['cpus'])==1
        x=100+scale*start
        w=scale*(end-start)
        y0=y+17+32*lane
        label=str(int(float(a['ghz'])))
        color=colors[2 if int(a['failures']) else int(a['backend']=='cpu')]
        rect(x,y0,w,26,color,'%s GHz, %.1f to %.1f seconds'%(label,start,end))
        text(x+w/2,y0+18,label,13 if w<24 else 15,'#ffffff',True,'middle')
    x=100+float(s['wall'])*scale
    line(x,y+10,x,y+145,'#142f44',1.8)
text(28,1193,'Lanes show overlapping intervals, independent of process ID. Idle capacity includes planning and RAM admission.',15)
svg.append('</svg>')
(root/'airfoil.svg').write_text('\n'.join(svg)+'\n')
