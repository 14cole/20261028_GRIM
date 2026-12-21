"""Reduce the scratch trials to portable, hash-linked records. Never reruns a solve."""
import csv,hashlib,json,sys,shutil
from pathlib import Path as P
import numpy as np
from trial import sha,compare,specimen
from shapes import CASES,FAMILIES
out=P('results')
out.mkdir(exist_ok=True)
def read(path):return json.loads(P(path).read_bytes())
def save(file,obj):(out/file).write_text(json.dumps(obj,allow_nan=False,separators=(',',':'))+'\n')
def table(name,rows):
    with (out/name).open('w',newline='') as f:
        wr=csv.DictWriter(f,fieldnames=rows[0],lineterminator='\n')
        wr.writeheader()
        wr.writerows(rows)
def matrix(file,digest):
    x=np.load(file,allow_pickle=False)
    assert sha(x)==digest and np.isfinite(x).all()
    return x
def records(directory,tag):
    z=read(directory/(tag+'.json'))
    assert z['quality'] and z['tag']==tag
    f=matrix(directory/(tag+'.npy'),z['fields'])
    assert f.shape==(361,2)
    assert [b['shape'][1] for b in z['batches']]==[256,105,256,105]
    assert z['backend']==('cpu' if tag.startswith('dense') else 'cpu_hmatrix')
    return z,f
def resources(z):
    p=z['parts']
    shared=all(t['shared_query_targets']==2 for t in p)
    count=[t['geometry_coefficients'] for t in p]
    if shared:assert len(set(count))==1
    return dict(coeff=count[0] if shared else sum(count),retained_mib=sum(t['retained_bytes'] for t in p)/2**20,
                rank=max(t['max_rank'] for t in p),shared=shared)
def report(key):
    folder=P('data')/key
    trial={}
    big=key=='skew3000'
    d,truth=records(folder,'dense0')
    trial['dense0']=d
    ref={}
    for tag in sorted(d['comparisons'],key=lambda name:name!='stock0'):ref[tag]=(folder,d,tag)
    if (folder/'dense1.json').exists():
        d1,v=records(folder,'dense1')
        assert np.array_equal(truth,v) and [b['x'] for b in d['batches']]==[b['x'] for b in d1['batches']]
        for name in d['comparisons']:assert d1['comparisons'][name]==d['comparisons'][name]
        trial['dense1']=d1
        for tag in ('select0','weighted0'):ref[tag]=(folder,d1,tag)
    other=P('enhanced')/folder
    if not big:
        if (other/'dense0.json').exists():
            de,v=records(other,'dense0')
            assert np.array_equal(truth,v) and [b['x'] for b in d['batches']]==[b['x'] for b in de['batches']]
            trial['denseE']=de
            ref['energy0']=(other,de,'energy0')
        else:ref['energy0']=(other,d,'stock0')
    family=next((k for k,v in FAMILIES.items() if key in v),'stress')
    _,_,_,freq,p=specimen(key)
    case=[]
    for tag,(directory,anchor,source) in ref.items():
        z,x=records(directory,tag)
        assert z['mesh']==d['mesh'] and z['scene']==d['scene'] and z['key']==key
        assert all(t['b']==b['b'] for t,b in zip(z['batches'],d['batches']))
        if source!=tag:
            baseline=trial[source]
            for col in ('fields','batches','scene','mesh','rhs','seeds'):assert z[col]==baseline[col]
        trial[tag]=z
        audit=[b['audit'][source] for b in anchor['batches']]
        field=compare(x,truth)
        assert anchor['comparisons'][source]==field
        fix=z['correction']
        case.append(dict(case=key,family=family,arm=z['arm'],ghz=freq,degree=p,n=z['n'],condition=z['condition'],
                 physical=max(t[0] for t in audit),equilibrated=max(t[1] for t in audit),
                 physical_misses=sum(t[2] for t in audit),eq_misses=sum(t[3] for t in audit),
                 **field,**resources(z),**{k:fix.get(k,0) for k in ('screen','hot','restore','refit','accepted','extra')},
                 same_as_stock=(z['fields']==trial['stock0']['fields']) if not big else '',reference=anchor['tag']+'-'+source))
    return case,trial
def timings():
    rows=[]
    for arm,names in [('local',['lane0','lane1']),('energy',['ab0','ab1']),('controlled',['q0','q1']),('prefit',['fit0','fit1','fit2'])]:
        for f in names:
            for key,rep,label,cpu,wall,solver,peak in (line.split() for line in P(f+'.log').read_text().splitlines()):
                if arm=='prefit':path=P('local/fitbench')/key/('timeW'+rep+label+'.json')
                elif arm=='local':path=P('data')/key/('time'+rep+label+'.json')
                else:path=(P('enhanced') if label=='energy' else P('.'))/'local'/('controlled' if arm=='controlled' else 'checks')/key/('timeC'+rep+label+'.json')
                z=read(path)
                for k in ('fields','scene','parts','seeds','rhs','quality','correction'):assert z[k]==allruns[key][label+'0'][k]
                assert float(peak)==z['peak']
                s=z['stages']
                rows.append(dict(study=arm,case=key,rep=rep,arm=label,cpu=cpu,parent_s=float(wall),solver_s=z['seconds'],rss_mib=z['peak'],
                         assembly_s=s['hmatrix_assembly'],factor_s=s['factorization'],fields=z['fields'],**resources(z)))
    table('timing.csv',rows)
def wing(prev):
    ds={}
    for tag,root in [('stock',prev/'foil-stock'),('guard',P('local/wing-guard')),('energy',P('enhanced/local/wing-energy'))]:
        ds[tag]=read(root/('results.json' if tag=='stock' else 'observed.json'))
        for pol in ('TE','TM'):
            rows=read(root/(pol+'-rows.json'))
            assert len(rows)==356
            for i,row in enumerate(rows):
                if tag=='stock':rowmap[pol,i]=row[0]
                else:assert rowmap[pol,i]==row[0]
                block.append(dict(arm=tag,pol=pol,dof=row[0],physical=row[1],scaled=row[2],list_scaled=row[3]))
    save('node140.json',ds)
    table('rows.csv',block)
    a={}
    for arm in ('tenth','guard','energy'):
        path=P('enhanced/raw') if arm=='energy' else P('raw')
        r=read(path/(arm+'.json'))
        x=matrix(path/(arm+'.npy'),r['fields'])
        if arm=='tenth':control=x
        a[arm]=dict(solve=r,delta_vs_tenth=compare(x,control),**resources(r))
    save('wing.json',a)
    for name in ('sweep.csv','sweep_rms.csv'):shutil.copyfile(P('raw')/name,out/name)
def physics(prev):
    def old(tag):
        path=prev/tag
        z=read(path/'stats.json')
        return matrix(path/'fields.npy',z['fields'])
    anchor=old('source1')
    z={}
    for name in ['source0','mesh750','mesh1500','ref','s','w','tail']:
        x=old(name)
        d=read(prev/name/'stats.json')
        z[name]=dict(digest=sha(x),smooth=compare(x,anchor),checks=d.get('checks'),mesh=d.get('mesh'))
    z['source1']=read(prev/'source1'/'stats.json')
    for case,name in [('skew750','mesh750'),('skew3000','ref')]:
        for arm,a in allruns[case].items():
            if arm=='denseE':continue
            path=(P('enhanced') if arm=='energy0' else P('.'))/'data'/case
            x=matrix(path/(arm+'.npy'),a['fields'])
            z[case+'-'+arm]=dict(smooth=compare(x,anchor),dense=compare(x,old(name)),digest=sha(x))
    assert z['ref']['mesh']==allruns['skew3000']['dense0']['mesh']
    save('physical.json',z)
if __name__=='__main__':
    rows=[];allruns={};block=[];rowmap={}
    for key in P('plan').read_text().split()+['skew3000']:
        case,trial=report(key)
        rows+=case
        allruns[key]=trial
    table('accuracy.csv',rows)
    save('audit.json',allruns)
    prev=P(sys.argv[1])
    physics(prev)
    wing(prev)
    timings()
