# far construction against stock, medians of three pairs; exclusive far time as in the 0055 stop rule
import json,statistics as S
D={}
for l in open('far9.jsonl'):
    r=json.loads(l);D.setdefault(r['case'],{}).setdefault(r['arm'],{})[r['rep']]=r
def far(r):
    f=r['fetch'];return r['st']['hmatrix_assembly']-f['exact'][0]-f['part'][0]
for c,d in sorted(D.items(),key=lambda x:x[0]):
    b,t=d['base'],d['rev'];q=[far(t[i])/far(b[i]) for i in(1,2,3)];m=lambda a,f:S.median(f(x) for x in a.values())
    print(f"{c:7} far {m(b,far):5.1f} {m(t,far):5.1f} ratio {S.median(q):.0%} [{min(q):.0%} {max(q):.0%}] near {m(b,lambda r:r['fetch']['exact'][0]):.1f} {m(t,lambda r:r['fetch']['exact'][0]):.1f} | asm {m(b,lambda r:r['st']['hmatrix_assembly']):.1f} {m(t,lambda r:r['st']['hmatrix_assembly']):.1f} | b {t[1]['st'].get('nested_bases')} c {t[1]['st'].get('nested_couplings')} n {t[1]['st'].get('nested_near')} | req {b[1]['op1']['req']} {t[1]['op1']['req']} | MiB {b[1]['op1']['MiB']},{b[1]['op2']['MiB']} {t[1]['op1']['MiB']},{t[1]['op2']['MiB']} | rank {b[1]['op1']['rank']} {t[1]['op1']['rank']} | refine {[s['refinement_steps'] for s in b[1]['solve']]} {[s['refinement_steps'] for s in t[1]['solve']]}")
