"""Extract portable summaries from the private arrays. No machine paths."""
from pathlib import Path
import numpy as np
import csv,hashlib,json,sys
root=Path(__file__).resolve().parent
p=root/'local'
out=root/'tables'
out.mkdir(exist_ok=True)
def read(file):
    return json.loads((p/file).read_bytes())
def save(name,data):
    (out/name).write_text(json.dumps(data,allow_nan=False,sort_keys=True)+'\n')
def csvout(name,rows):
    with (out/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def stats(k):return read(k+'/stats.json')
def sha(a):return hashlib.sha256(a.tobytes()).hexdigest()
def fields(k):
    a=np.load(p/k/'fields.npy',allow_pickle=False)
    assert a.shape==(361,2) and np.isfinite(a).all() and sha(a)==stats(k)['fields']
    return a
def compare(x,ref):
    level=abs(ref)/abs(ref).max()
    err=abs(x-ref)/abs(ref).max()
    use=level>=1e-4
    ratio=x[use]/ref[use]
    assert np.isfinite(ratio).all() and np.all(abs(ratio)>0)
    return dict(field=float(err.max()),f_over=int(sum(err>1e-10)),angle=int(err.argmax()),
        db=float(abs(20*np.log10(abs(ratio))).max()),degrees=float(abs(np.angle(ratio,deg=True)).max()),
        weak=float(level.min()),nulls=int(sum(~use)),below=float(err[~use].max(initial=0.)))
def solution():
    dense=fields('ref')
    assert np.array_equal(dense,fields('ref2'))
    d,r=stats('ref'),stats('ref2')
    assert d['fields']=='4e0d524909e631879c1ae10ed4e9e8400dcaf0af0039bd411708829e518553c9'
    assert stats('s')['fields']=='cb8f658a3d191f718c2653b994a9b8dec24dc0c7446743e50dc4dbbf888d9eed'
    for b,c in zip(d['batches'],r['batches']):
        for key in ['x','b','shape']:assert b[key]==c[key]
        assert b['tests']['s']==c['tests']['s']
    rows=[]
    labels=['s','s1','s2','sd','tail','tail1','tail2','w','w1','w2','scale','scale1','scale2','pair']
    save('solves.json',{t:stats(t) for t in labels+['ref','ref2']})
    for k in labels:
        a=stats(k)
        assert a['mesh']==d['mesh']==r['mesh'] and a['n']==12000
        assert a['quality'] and a['backend']=='cpu_hmatrix'
        test=d if k in d['batches'][0]['tests'] else r
        for b,c in zip(test['batches'],a['batches']):
            assert b['b']==c['b'] and b['shape']==c['shape']
            for f,file_sha in [('x',c['x']),('hx',b['tests'][k]['hx'])]:
                val=np.load(p/k/f"{f}{b['i']}.npy",mmap_mode='r',allow_pickle=False)
                assert sha(val)==file_sha
        for pol,channel in enumerate(('VV','HH')):
            sub=test['batches'][2*pol:2*pol+2]
            assert [b['shape'][1] for b in sub]==[256,105]
            s=[b['tests'][k] for b in sub]
            rows.append(dict(tag=k,channel=channel,physical=max(b['total']['p'] for b in s),
                equilibrated=max(b['total']['q'] for b in s),retained=max(b['retained']['q'] for b in s),
                operator=max(b['operator']['q'] for b in s),p_over=sum(b['total']['pq'] for b in s),
                eq_over=sum(b['total']['qq'] for b in s),**compare(fields(k)[:,pol],dense[:,pol])))
    csvout('solution.csv',rows)
    for prefix in ['s','tail','w','scale','pair','sd']:
        subset=[a for a in rows if a['tag'].rstrip('12')==prefix]
        print(prefix,sum(a['eq_over'] for a in subset),sum(a['f_over'] for a in subset),
              *['%.3g'%max(a[k] for a in subset)for k in ('physical','equilibrated','retained','operator','field','db','degrees')])
def physics():
    labels=['mesh750','mesh1500','ref','s','sd','tail','w','scale','pair','source0']
    save('physics.json',{t:stats(t) for t in ['source0','source1','mesh750','mesh1500']})
    rows=[]
    for t in labels:
        x=fields(t)
        for q,pol in enumerate(('VV','HH')):
            rows.append(dict(tag=t,channel=pol,**compare(x[:,q],fields('source1')[:,q])))
        print(t,*(r['field'] for r in rows[-2:]))
    csvout('boundary.csv',rows)
def timed():
    rows=[]
    for rep in range(3):
        for tag in ('s','w'):
            k='time'+tag+str(rep)
            r=stats(k)
            base=tag+str(rep) if rep else tag
            assert np.array_equal(fields(k),fields(base)) and r['parts']==stats(base)['parts']
            assert r['quality'] and r['n']==12000
            t=r['stages']
            rows.append(dict(tag=base,rep=rep,mode=tag,field_hash=r['fields'],peak_mib=r['peak'],
                solver=r['seconds'],elapsed=r['elapsed'],assembly=t['hmatrix_assembly'],factor=t['factorization'],
                conditioning=t['condition_estimation'],rhs=t['rhs_compression'],rhs_count=r['calls'],
                coeff=r['parts'][0]['geometry_coefficients'],op_mib=sum(d['retained_bytes']for d in r['parts'])/2**20,
                rank=max(d['max_rank']for d in r['parts'])))
    csvout('timing.csv',rows)
    for key in ('solver','elapsed','peak_mib','assembly','factor','op_mib','coeff'):
        x=np.array([r[key] for r in rows]).reshape(3,2)
        delta=x[:,1]/x[:,0]-1
        print(key,np.median(x,axis=0),delta,np.median(delta))
def wing(tags):
    rows=[]
    for t in tags:
        folder='foil-'+t+'/'
        d=read(folder+'results.json')
        assert d['variant']==t
        assert len(d['visits'])==4
        save('wing-'+t+'.json',d)
        for g in d['details']:
            pol=g['pol']
            mat=np.asarray(read(folder+pol+'-rows.json'))
            assert mat.shape==(356,4) and g['sc_over']==sum(mat[:,2]>1e-11) and g['ph_over']==sum(mat[:,1]>1e-11)
            assert g['scaled']==max(mat[:,2]) and g['remainder']<1e-11
            assert np.isfinite(mat).all()
            for key in ('order','exact'):
                assert g[key]==next(x[key] for x in read('foil-stock/results.json')['details'] if x['pol']==pol)
            gate=next(r for r in d['visits'] if r['pol']==pol and r['seed'])
            rows.append(dict(tag=t,pol=pol,sampled=gate['scaled'],gate=gate['outcome'],rank=g['rank'],
                maxrank=gate['maxrank'],mib=gate['payload']/2**20,physical=g['physical'],ph_over=g['ph_over'],
                scaled=g['scaled'],sc_over=g['sc_over'],other=g['remainder'],fit=g['interpolation']['peak'],
                trunc=g['truncation']['peak'],peak_dof=g['peak_dof'],time=d['elapsed'],rss=d['peak']))
    csvout('wing.csv',rows)
    for t in tags:
        r=[x for x in rows if x['tag']==t]
        print(t,[x['sc_over']for x in r],max(x['scaled']for x in r),sum(x['mib']for x in r),r[0]['time'],r[0]['rss'])
if __name__=='__main__':
    for key in sys.argv[1:]:
        if key=='solution':solution()
        elif key=='physics':physics()
        elif key=='timed':timed()
        elif key.startswith('wing='):wing(key.split('=')[1].split(','))
        else:raise ValueError(key)
