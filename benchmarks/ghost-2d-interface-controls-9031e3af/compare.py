import csv,json,hashlib
from pathlib import Path
import numpy as np
from gates import gate
def read(tag):
    d=json.loads(Path('raw',tag+'.json').read_text())
    v=np.load(Path('raw',tag+'.npy'),allow_pickle=False)
    assert d['tag']==tag and hashlib.sha256(v.tobytes()).hexdigest()==d['digest']
    return d,v
def assemble():
    rows=[]
    for path in sorted(Path('raw').glob('*-lu.json')):
        base,ref=read(path.stem)
        exact=None
        if base['case'].startswith('circle_') and path.stem.startswith('ring-'):
            from shell import exact as series
            eps=float(base['case'].split('_')[1])
            exact=series(base['f'],eps,36)
            for q in [series(base['f'],eps,24),series(base['f'],eps,36,True)]:
                np.testing.assert_allclose(exact,q,rtol=1e-13,atol=2e-13)
        for tag,checks in base['checks'].items():
            d,v=read(tag)
            for k in ['case','snapshot','f','angles','p','dofs']:
                assert d[k]==base[k],(k,tag)
            g,details=gate(v,ref,checks,d,base)
            residual=np.concatenate([np.maximum(q[0],q[1]) for q in checks])
            field=details['delta'].T.ravel()
            assert field.size==residual.size
            g['field_miss']=int(np.sum(field>1e-10))
            g['any_miss']=int(np.sum((field>1e-10)|(residual>1e-12)))
            # The independent cylinder solution uses the smooth interface.
            ser=lambda x: float(np.max(abs(x-exact)/abs(exact))) if exact is not None else ''
            op=d['operators'];t=d.get('test_variant',{})
            # A single query for several targets is reported once per target.
            shared=all(o.get('shared_query_targets')==len(op) and o.get('geometry_coefficients')==op[0].get('geometry_coefficients') for o in op)
            total=op[0]['geometry_coefficients'] if shared else d['requests']
            one=dict(tag=tag,case=d['case'],tree=d['tree'],frequency=d['f'],degree=d['p'],dofs=d['dofs'],
                     backend=d['backend'],experiment=d['fit'][0],gate=d['gate'],cond=d['cond'],
                     requests=total,dense_lists=sum(o.get('dense_interaction_lists',0) for o in op),storage_MiB=sum(o['retained_bytes'] for o in op)/2**20,
                     rank=max(o.get('max_rank',0) for o in op),irank=d['irank'],
                     cpu_s=d['cpu'],rss_MiB=d['rss'],seconds=d['seconds'],analytic_dense=ser(ref),analytic=ser(v),
                     mixed=t.get('mixed'),same=t.get('same'),**g)
            rows.append(one)
            print('%-19s %3d %.2g %.2g %5.2f %5.1f %3i  %s'%(tag,g['num_miss'],g['scaled'],g['field'],total/1e6,one['storage_MiB'],one['rank'],'pass' if g['strict_ok'] else 'outside strict target'))
    if rows:
        with open('comparisons.csv','w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    return rows
if __name__=='__main__': assemble()
