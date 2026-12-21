"""Matched comparisons without a production change."""
import sys
from runner38 import *
from smooth38 import evaluate

def grid():
    for detune in [-80,-5,-1,-.2,-.05,0,.05,.2,1,5,80]:
        yield 'offset'+str(detune),dict(family='skew',n=328,core=400,f=round(1.48+detune/1000,7))
    for a in [.02,.2,2.,10.]:
        yield 'loss'+str(a),dict(family='skew',n=328,core=400,f=1.48,loss=a)
    for c in [20,100,200,800]:
        yield 'contrast'+str(c),dict(family='skew',n=328,core=c,f=1.48)
    for c in [17,400]:
        yield 'circle'+str(c),dict(family='ring',n=328,core=c,f=1.48 if c==400 else .87)
    yield 'lobes',dict(family='lobes',n=324,core=9,f=.72)

def one(item):
    name,g=item
    def reference(n):
        return evaluate(g['family'],n,g['f'],g['core'],g.get('loss',0.))[0]
    x=reference(256)
    y=reference(384)
    one=metric(x,y)
    table={}
    for label,v,form in [('base','sample','base'),('mean','mean','base'),('flip','sample','core'),('joint','mean','core')]:
        rec,z=run(dict(**g,variant=v,form=form))
        table[label]=dict(rec,vs=metric(z,y))
    print(name, 'ref=%.1g'%max(one['rel']), [(k,round(t['condition']), '%.3g'%t['vs']['rel'][0]) for k,t in table.items()],flush=True)
    return dict(name=name,reference=one,table=table)

def extra(item):
    name,g=item
    family=g['family']
    y=next(decode(r) for r in load('raw/reference.gz') if r['family']==family)
    rec,z=run(g)
    return dict(rec,name=name,vs=metric(z,y))

def more():
    for n,p in [(328,1),(656,1),(328,2),(328,3),(656,2)]:
        for v in (['sample','mean'] if n*p<=656 else ['mean']):
            for form in (['core','corex0.25'] if p==1 else ['core','base']):
                if n==328 and p==1 and v=='sample':continue
                if p==2 and n==328 and form=='base':continue
                yield f'{n}p{p}_{v}_{form}',dict(family='skew',n=n,p=p,variant=v,form=form)
    for form in ['base','core']:
        for v in ['mean','sample']:
            yield f'lobes_{form}_{v}',dict(family='lobes',n=324,f=.72,core=9,variant=v,form=form)

if __name__=='__main__':
    if sys.argv[1]=='grid':stream(sys.argv[2],parallel(list(grid()),4,one))
    else:stream(sys.argv[2],parallel(list(more()),3,extra))
