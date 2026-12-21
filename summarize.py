"""Compact digests, comparison records and timing pairs. No large arrays in Git."""
import csv,json,sys,hashlib,math
from statistics import median
import large
from large import here,np,probe,keys,trial
out=here/'results'
def save(name,body):
    (out/(name+'.json')).write_text(json.dumps(body,indent=2,allow_nan=False)+'\n')
def read(path):
    return json.loads(path.read_bytes())
def fields(d,tag):
    r=read(d/(tag+'.json'))
    assert r['quality'] and len(r['batches'])==4 and sum(b['shape'][1] for b in r['batches'])==722
    x=np.load(d/(tag+'.npy'),allow_pickle=False)
    assert x.shape==(361,2) and probe.sha(x)==r['fields']
    return r,x
def cost(d,tag):
    z=read(d/(tag+'.json'))
    p=z['parts']
    assert z['quality'] and z['backend']=='cpu_hmatrix' and z['threads']==1
    t=z['stages']
    return dict(wall=float((d/(tag+'.wall')).read_text()),solver=z['seconds'],assembly=t['hmatrix_assembly'],
        operators=t.get('operators'),factor=t['factorization'],peak_MiB=z['peak'],rank=max(v['max_rank'] for v in p),
        retained_MiB=sum(v['retained_bytes'] for v in p)/2**20,entries=sum(v['geometry_coefficients'] for v in p)//max(v['shared_query_targets'] or 1 for v in p),
        fields=z['fields'],size=z['n'],rhs=z['rhs'],condition=z['condition'],sample=max(v['sampled_row_error'] for v in p),pair_visits=z['events'].get('eligible',0))
def compare(d):
    a,x=fields(d,'base')
    b,y=fields(d,'radial')
    assert a['mesh']==b['mesh'] and a['scene']==b['scene'] and a['n']==b['n'] and a['seeds']==b['seeds']
    assert np.isfinite(x).all() and np.isfinite(y).all()
    batches=[]
    for j,(ba,bb) in enumerate(zip(a['batches'],b['batches'])):
        assert ba['b']==bb['b'] and ba['shape']==bb['shape']
        u,v=[np.load(d/(s+'-x%d.npy'%j),allow_pickle=False) for s in ('base','radial')]
        assert ba['x']==probe.sha(u) and bb['x']==probe.sha(v)
        rel=np.max(abs(u-v),axis=0)/np.max(abs(u),axis=0)
        batches.append(dict(columns=u.shape[1],excitation=ba['b'],base=ba['x'],radial=bb['x'],solution_peak=float(rel.max())))
        del u,v
    return dict(mesh=a['mesh'],scene=a['scene'],size=a['n'],base=a['fields'],radial=b['fields'],batches=batches,change=trial.compare(y,x))
def summarize():
    data={}
    for key in keys:
        d=here/'work'/key
        row=data[key]=compare(d)
        for s in ('base','radial'):row[s+'_capture']=cost(d,s)
        print(key,'field change',row['change']['peak'],'solution change',max(x['solution_peak']for x in row['batches']))
    save('large',data)
def controls():
    data={}
    for key in keys:
        d=here/'work'/('small'+key)
        row=data[key]=compare(d)
        ref,x=fields(d,'direct')
        assert ref['mesh']==row['mesh'] and ref['scene']==row['scene']
        row.update(reference=ref['fields'],audits=ref['batches'],comparison=ref['comparisons'])
        for arm in ['base','radial']:
            a,y=fields(d,arm)
            assert trial.compare(y,x)==ref['comparisons'][arm]
            print(key,arm,row['size'],ref['comparisons'][arm]['peak'],*[max(z['audit'][arm][j]for z in ref['batches'])for j in (0,1)])
    save('reduced',data)
def smooth():
    ref=[]
    details=[]
    for j in range(2):
        loc=large.kit/'local'/('source%d'%j)
        y=np.load(loc/'fields.npy',allow_pickle=False)
        stats=read(loc/'stats.json')
        assert probe.sha(y)==stats['fields']
        details.append({k:stats[k] for k in ('fields','checks','settings')})
        ref.append(y)
    r=dict(grids=details,grid_change=trial.compare(*ref))
    for tag in ('smallskew3750','skew3750'):
        r[tag]={}
        for s in ['base','radial']:
            res,x=fields(here/'work'/tag,s)
            r[tag][s]=trial.compare(x,ref[1])
            print(tag,s,r[tag][s]['peak'])
    save('continuous',r)
def timing():
    data={}
    for i,key in enumerate(keys):
        if key not in ('shield15','cards'):continue
        d=here/'work'/key
        pairs=[]
        for j in range(1,4):
            row=dict(first=('base','radial')[(i+j)%2],rep=j)
            for s in ['base','radial']:
                a=row[s]=cost(d,'time'+str(j)+s)
                ref=cost(d,s)
                for k in ('fields','size','rhs','rank','entries','pair_visits','retained_MiB','sample'):
                    assert a[k]==ref[k],(key,j,s,k)
            row['pct']={m:100*(row['radial'][m]/row['base'][m]-1) for m in ('wall','solver','assembly','operators','factor','peak_MiB')}
            pairs.append(row)
        totals={m:median(r['pct'][m] for r in pairs) for m in pairs[0]['pct']}
        data[key]=dict(pairs=pairs,median=totals)
        print(key,totals)
    save('timing',data)
if __name__=='__main__':
    for item in sys.argv[1:]:
        {'large':summarize,'reduced':controls,'smooth':smooth,'timing':timing}[item]()
