import json
R=[json.loads(l) for l in open('split3.jsonl')];D={}
for r in R:D.setdefault(r['case'],{})[r['arm']]=r
print('case N | wall b/t | near b/t | validation b/t | far b/t | far ratio | far+near growth ratio | coeff M b/t')
for c,d in D.items():
    v={}
    for a,r in d.items():
        f=r['fetch'];n=f['exact'][0];p=f['part'][0];v[a]=(r['wall'],n,p,r['st']['hmatrix_assembly']-n-p,r['op1']['req'],r['st'].get('nested_bases',0)+r['st'].get('nested_couplings',0))
    b,t=v['base'],v['trial2']
    print(c,d['base']['N'],'| %.1f %.1f | %.1f %.1f | %.1f %.1f | %.1f %.1f (b+c %.1f) | %.0f%% | %.0f%% |'%(b[0],t[0],b[1],t[1],b[2],t[2],b[3],t[3],t[5],100*t[3]/b[3],100*(t[3]+t[1]-b[1])/b[3]),b[4],t[4])
