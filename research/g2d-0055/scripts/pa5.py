import json
from statistics import median as md
R=[json.loads(l) for l in open('auto5.jsonl')];G=[];P=[]
for k in dict.fromkeys(r['key'] for r in R):
    a={x:{r['rep']:r for r in R if r['key']==k and r['arm']==x} for x in('base','trial2')}
    if any('fail' in r for r in R if r['key']==k):print(k,'FAIL')
    b=[a['base'][i] for i in(1,2,3)];t=[a['trial2'][i] for i in(1,2,3)];m=lambda q,f:md(x[f] for x in q)
    G.append(1-m(t,'wall')/m(b,'wall'));P.append(m(t,'peak')/m(b,'peak')-1)
    print(k,b[0]['N'],{x['be'] for x in b+t},*[x['wall'] for x in b],'|',*[x['wall'] for x in t],'|',*['%.3f'%(y['wall']/x['wall']) for x,y in zip(b,t)],'| -%.1f%%'%(100*G[-1]),'| peak %d/%d %+.1f%%'%(m(b,'peak'),m(t,'peak'),100*P[-1]),'asm %.1f/%.1f'%(m(b,'asm'),m(t,'asm')))
print('median gain %.1f%% peak %+.1f%%'%(100*md(G),100*md(P)))
