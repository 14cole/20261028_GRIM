import json,sys
from statistics import median as md
R=[json.loads(l) for l in open(sys.argv[1])]
keys=list(dict.fromkeys(r['key'] for r in R));G=[];P=[];AS=[]
print('case N | base wall x3 | trial wall x3 | pair ratios | median gain | peak b/t MB | assembly b/t | MiB/op b/t | nested b+c | serr max b/t')
for k in keys:
    a={x:{r['rep']:r for r in R if r['key']==k and r['arm']==x} for x in('base','trial')}
    bad=[r for r in R if r['key']==k and 'fail' in r]
    if bad:print(k,'FAIL',[(r['arm'],r['fail']) for r in bad])
    c=[i for i in a['base'] if i in a['trial'] and 'wall' in a['base'][i] and 'wall' in a['trial'][i]]
    if not c:continue
    b=[a['base'][i] for i in c];t=[a['trial'][i] for i in c]
    m=lambda q,f:md(f(x) for x in q);W=lambda x:x['wall'];pk=lambda x:x['peak'];asm=lambda x:x['st']['hmatrix_assembly']
    g=1-m(t,W)/m(b,W);G.append(g);P.append(m(t,pk)/m(b,pk)-1)
    op=lambda x:max(v['MiB'] for q,v in x.items() if q[:2]=='op');se=lambda q:max(v['serr'] for x in q for n,v in x.items() if n[:2]=='op')
    print(k,b[0]['N'],'|',*map(W,b),'|',*map(W,t),'|',*('%.3f'%(y['wall']/x['wall']) for x,y in zip(b,t)),'| %+.1f%%'%(-100*g),'| %d/%d %+.1f%%'%(m(b,pk),m(t,pk),100*P[-1]),'| %.1f/%.1f'%(m(b,asm),m(t,asm)),'|',op(b[0]),op(t[0]),'| %.1f'%m(t,lambda x:x['st'].get('nested_bases',0)+x['st'].get('nested_couplings',0)),'| %.1e/%.1e'%(se(b),se(t)),t[0]['be'])
print('median gain %.1f%%  median peak %+.1f%%'%(100*md(G),100*md(P)))
