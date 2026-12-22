# paired table: medians over fresh pairs, worst and best single pair
import json,sys,statistics as S
for f in sys.argv[1:]:
    R=[json.loads(l) for l in open(f)];K={};A=sorted({r['arm'] for r in R}-{'rev'})[0]
    for r in R:
        k=r.get('key') or r['case'];K.setdefault(k,{}).setdefault(r['rep'],{})[r['arm']]=r
    print('\n'+f,A,'-> rev');W=[];P=[]
    for k,v in K.items():
        bad=[(i,a,q.get('fail')) for i,p in v.items() for a,q in p.items() if q.get('fail')]
        if bad:print(k,'FAIL',bad);continue
        m=lambda a,x:S.median(p[a][x] for p in v.values());w=[p['rev']['wall']/p[A]['wall']-1 for p in v.values()];q=[p['rev']['peak']/p[A]['peak']-1 for p in v.values()]
        N=next(iter(v.values()))['rev'];dw=m('rev','wall')/m(A,'wall')-1;dp=m('rev','peak')/m(A,'peak')-1;W.append(dw);P.append(dp)
        print(f"{k:16} n{len(v)} N{N['N']:6} {N['be'][:9]} wall {m(A,'wall'):6.1f} {m('rev','wall'):6.1f} {dw:+6.1%} [{min(w):+.1%} {max(w):+.1%}] peak {m(A,'peak'):5.0f} {m('rev','peak'):5.0f} {dp:+6.1%} [{min(q):+.1%} {max(q):+.1%}]",(f"asm {m(A,'asm'):.1f} {m('rev','asm'):.1f} nested {[p['rev']['nested'] for p in v.values()]}" if 'asm' in N else ''))
    if W:print('median wall %+.1f%% worst %+.1f%% | median peak %+.1f%% worst %+.1f%%'%(100*S.median(W),100*max(W),100*S.median(P),100*max(P)))
