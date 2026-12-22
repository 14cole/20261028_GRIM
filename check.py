"""Local numerical and timing checks. Offline, no replay or remote commands."""
from pathlib import Path
import argparse,hashlib,json,math,statistics
import numpy as np

def fields(d,tag):
    x=np.load(d/(tag+'.npy'),allow_pickle=False)
    if x.shape!=(361,2) or not np.isfinite(x).all():raise ValueError(tag)
    return x

def load(d,tag,threads):
    row=json.loads((d/(tag+'.json')).read_bytes())
    assert row['quality'] and row['tag']==tag and row['key']==d.name and row['threads']==threads
    assert row['seconds']>0 and row['peak']>0
    if row['platform']=='win32':assert row['peak_commit']>0
    assert len(row['fields'])==64 and row['arm'] in ('paired','light','dense','stock')
    if row['arm']=='dense':return row
    joint=d.name!='loose' and row['arm'] in ('paired','light')
    assert row['backend']=='cpu_hmatrix' and len(row['parts'])==2
    assert all(part['shared_query_targets']==(2 if joint else 1) for part in row['parts'])
    if joint:assert row['events']['shared']>0
    if joint and row['arm']=='light':assert row['events']['deferred']==row['events']['restored']==2
    return row

def check(d,threads):
    ref=load(d,'dense',threads)
    assert ref['backend']=='cpu'
    assert set(ref['comparisons'])=={'stock','paired','light'} and len(ref['batches'])==4
    source=fields(d,'dense')
    assert hashlib.sha256(source.tobytes()).hexdigest()==ref['fields']
    rows=[]
    for tag in ['stock','paired','light']:
        r=load(d,tag,threads)
        assert r['arm']==tag and len(r['batches'])==4
        for key in ('scene','mesh','n','python','platform','scipy','numpy'):assert ref[key]==r[key]
        test=fields(d,tag)
        assert hashlib.sha256(test.tobytes()).hexdigest()==r['fields']
        err=float((abs(test-source)/abs(source).max(axis=0)).max())
        assert abs(err-ref['comparisons'][tag]['peak'])<1e-20 and err<=1e-10
        for i,(a,b) in enumerate(zip(ref['batches'],r['batches'])):
            assert a['b']==b['b'] and a['shape']==b['shape']==[ref['n'],(256,105)[i%2]]
            x=np.load(d/(tag+'-x%d.npy'%i),allow_pickle=False)
            assert np.isfinite(x).all() and hashlib.sha256(x.tobytes()).hexdigest()==b['x']
            p,q,m,n=a['audit'][tag]
            assert m==n==0 and 0<=p<=1e-12 and 0<=q<=1e-12
        rows.append(r)
    for label in ('fields','batches','parts','condition','rhs'):
        assert rows[1][label]==rows[2][label],label
    if d.name=='loose':assert rows[0]['fields']==rows[2]['fields']
    return max(v['peak'] for v in ref['comparisons'].values())

def pairs(d,threads):
    out=[]
    for i in range(1,4):
        a,b=[load(d,'time'+str(i)+mode,threads) for mode in ('paired','light')]
        assert (a['arm'],b['arm'])==('paired','light')
        for key in ('scene','n','platform','python','scipy','numpy','parts','fields','condition','rhs'):
            assert a[key]==b[key],key
        if out:assert a['fields']==out[0]['fields']
        out.append(dict(round=i,fields=a['fields'],**{k:[a[k],b[k]] for k in ('seconds','peak','peak_commit')}))
    return out

if __name__=='__main__':
    if not __debug__:raise RuntimeError('do not disable assertions')
    p=argparse.ArgumentParser()
    p.add_argument('out',type=Path)
    p.add_argument('--threads',type=int,choices=[1,4],default=1)
    p.add_argument('--timing',choices=['cards','fan'])
    a=p.parse_args()
    d=a.out/('workers'+str(a.threads))
    if a.timing:
        r=pairs(d/a.timing,a.threads)
        print(json.dumps(r))
        for k in ('seconds','peak','peak_commit'):
            if r[0][k][0] is not None:print(k,statistics.median(100*(x[k][1]/x[k][0]-1) for x in r))
    else:
        for key in ('ramp','strips','fansmall','loose'):print(key,check(d/key,a.threads))
