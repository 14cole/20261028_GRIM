"""Interaction follow-up only. No post-hoc changes to the timing candidate."""
from pathlib import Path
import sys,subprocess,os,json
here=Path(__file__).resolve().parent
targets=['contrast100','ecc','loss','stack','extreme','cyl384','cyl768']
def one(k,t):
    sys.path.insert(0,str(here.parent/'run'))
    import trial57 as prior
    prior.D=here
    if t=='direct':
        prior.main(k,'dense','direct')
        return
    import radial,panels
    radial.install()
    panels.install()
    prior.main(k,'pow',t,int(t[-1]))
    dst=here/'work'/k/(t+'.json')
    r=json.loads(dst.read_bytes())
    r.update(endpoint=dict(radial.counter),regular=dict(panels.calls))
    dst.write_text(json.dumps(r,allow_nan=False)+'\n')
def group(k):
    for t in (['guard0','guard2','guard4'] if k=='contrast100' else ['guard0'])+['direct']:
        subprocess.run([sys.executable,'-B','guarded.py',k,t],check=True)
    subprocess.run([sys.executable,'-B','release.py',k,'direct'],check=True)
def report():
    src=here.parent/'run'/'results'
    rows={(x['key'],x['tag']):x for x in json.loads((src/'runs.json').read_bytes())}
    report=[]
    for k in targets:
        d=here/'work'/k
        doc=json.loads((d/'direct.json').read_bytes())
        assert doc['fields']==json.loads((d/'ref.json').read_bytes())['fields']
        for t,e in doc['comparisons'].items():
            tag='pow'+t[-1]
            base=rows[k,tag]
            ref,=[r for (case,name),r in rows.items() if case==k and tag in r.get('comparisons',{})]
            assert ref['fields']==doc['fields']
            b=json.loads((d/(t+'.json')).read_bytes())
            assert b['seeds']==base['seeds'] and b['scene']==base['scene']==doc['scene']
            assert b['mesh']==base['mesh']==doc['mesh'] and b['quality'] and b['events']['layers']==2
            assert all(v['b']==u['b']==w['b'] for v,u,w in zip(doc['batches'],base['batches'],b['batches']))
            g=[v['audit'][t] for v in doc['batches']]
            h=[v['audit'][tag] for v in ref['batches']]
            def summarize(x,y):
                return dict(max_physical=max(v[0] for v in x),max_eq=max(v[1] for v in x),p_miss=sum(v[2] for v in x),eq_miss=sum(v[3] for v in x),**y)
            z=dict(case=k,seed=b['rep'],n=b['n'],prior=summarize(h,ref['comparisons'][tag]),joint=summarize(g,e),
                   scene=b['scene'],mesh=b['mesh'],reference=doc['fields'],fields=b['fields'],backend=b['backend'],
                   regular=b['regular'],endpoint=b['endpoint'])
            print(k,t,z['joint'],flush=True)
            report.append(z)
    (here/'results'/'guarded.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':
    if len(sys.argv)==3:one(*sys.argv[1:])
    elif sys.argv[1]=='report':report()
    else:
        i=int(sys.argv[1])
        for k in [targets[0:2],targets[2:4],targets[4:5],targets[5:]][i]:group(k)
