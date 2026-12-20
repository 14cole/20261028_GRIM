"""Rebuild compact tables. No solver code or shell commands are run."""
import csv,hashlib,json,statistics as s
from pathlib import Path
import numpy as np
def read(p):return json.loads(Path(p).read_text())
def sha(a):return hashlib.sha256(a.tobytes()).hexdigest()
def save(label,rows,out):
    assert len(rows)>0
    with (out/(label+'.csv')).open('x',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader();w.writerows(rows)
def conditions(out):
    rows=[]
    files=sorted(Path('conditions').glob('*-audit.json'))
    assert len(files)==16
    for file in files:
        d=read(file)
        assert len(d['tests'])==2
        for pol,t in zip(('VV','HH'),d['tests']):
            rec=dict(case=d['case'],pol=pol,n=t['n'],full=t['full'],column=t['column'],defect=t['defect'])
            for w in (2,8,16):
                m=[r for r in t['reps'] if r[0]==w]
                assert len(m)==6 and len(set(v[1] for v in m))==1
                v=m[0][1]
                assert 0<v<=t['full']*(1+1e-8)
                rec.update({f'est{w}':v,f'miss{w}':int(v<=1e6<t['full']),f'cpu{w}':s.median(x[2] for x in m),f'wall{w}':s.median(x[3] for x in m)})
            rows.append(rec)
    save('condition',rows,out)
    print('Widths',len(rows),'over',sum(r['full']>1e6 for r in rows))
    for w in (2,8,16):
        print(w,sum(x[f'miss{w}'] for x in rows),sum(x[f'cpu{w}'] for x in rows),s.median(x[f'cpu{w}']/x['cpu2'] for x in rows))
    for tag in ('weak_850_780','petal_850_752','ferrite_850_736'):
        y=[read(f'bench/{tag}-{w}.json') for w in (2,8,16)]
        assert len(set(x['digest'] for x in y))==1
        for w,x in zip((2,8,16),y):
            assert all(abs(r[f'est{w}']/u['reps'][0][1]-1)<1e-9 for r,u in zip([r for r in rows if r['case']==tag],x['tests']))
    stream=list(csv.DictReader(open('stream/streams.csv')))
    assert len(stream)==64 and [int(x['stream']) for x in stream]==list(range(64))
    print('Streams',[[x['stream'] for x in stream if float(x[w])<=1e6<float(x['full'])] for w in ['2','8','16']])

def storage(r):return sum(a['retained_bytes'] for a in r['ops'])
def ranks(r):return max(a['max_rank'] for a in r['ops'])
def coating(out):
    rows=[]
    assert len(list(Path('coat').glob('*.json')))==7
    for p in sorted(Path('coat').glob('*.json')):
        y=read(p)
        assert y['dense_off']['digest']==sha(np.load(p.with_suffix('.npy'),allow_pickle=False))
        for key in ['standard_auto','standard_off','weighted_auto','weighted_off']:
            r=y[key];a=r['audit']
            assert len(a)==4 and [x['columns'] for x in a]==[256,105,256,105]
            assert r['error']['points']==722
            rows.append(dict(case=p.stem,mode=key,n=r['unknowns'],gate=r['gate'],ph=max(x['full']['ph'] for x in a),
                eq=max(x['full']['eq'] for x in a),physical_misses=sum(x['full']['pmiss'] for x in a),
                vv_misses=sum(x['full']['miss'] for x in a[:2]),hh_misses=sum(x['full']['miss'] for x in a[2:]),
                op=max(x['operator']['eq'] for x in a),retained=max(x['retained']['eq'] for x in a),
                field=r['error']['field'],field_misses=r['error']['field_miss'],db=r['error']['db'],phase=r['error']['phase'],
                queries=r['requests'],stored=storage(r),rank=ranks(r),inverse_rank=r['irank']))
    save('coat',rows,out)
    for k in ['standard_auto','standard_off','weighted_auto','weighted_off']:
        m=[r for r in rows if r['mode']==k]
        print(k,[sum(x[w] for x in m) for w in ['physical_misses','vv_misses','hh_misses','field_misses']],
              ['%.3g'%max(x[w] for x in m) for w in ['ph','eq','retained','op','field','db','phase']])

def flux(out,which):
    rows=[]
    for tag in ['petal_850_752','ellipse']:
        ref=read(f'{which}/{tag}-ref.json')
        assert ref['closure']<1e-11
        assert read('flux/'+tag+'-ref.json')['sha']==ref['sha']
        comparison=which=='native'
        for seed in list(range(32,51))+[61]:
            d=read(f'{which}/{tag}-{seed}.json')
            assert d['seed']==seed
            rec=dict(case=tag,seed=seed,n=ref['shape'][0])
            if comparison:
                assert d['closure']<1e-12
                rec.update(eq=d['eq'],ph=d['ph'],eq_miss=d['emiss'],gate=d['gate'],closure=d['closure'],
                           requests=d['q'],stored=d['retained'],maxrank=d['rank'])
            else:
                rec.update(closure=d['source_closure'],requests=d['list_entries'],stored=d['bytes'],maxrank=d['maxrank'])
            rec.update(field=d['base']['field'],miss=d['base']['miss'],db=d['base']['db'],phase=d['base']['phase'],
                     rows=d['exact_rows' if comparison else 'exact_inner']['field'],
                     self_field=d['exact_self']['field'] if comparison else d['exact_source'][2])
            for j,k in enumerate(['k4','k12']):
                rec.update({k:d[k]['field'],k+'_miss':d[k]['miss'],k+'_queries':d['extra_entries'][j],k+'_bytes':d['extra_bytes'][j]})
            rows.append(rec)
        sub=rows[-20:]
        print(which,tag,'sum misses',[sum(x[f] for x in sub) for f in ['miss','k4_miss','k12_miss']])
        for k in ['field','rows','self_field','k4','k12']:
            print(k,'%.3g %.3g'%(s.median(x[k] for x in sub),max(x[k] for x in sub)),sum(x[k]>x['field'] for x in sub))
        print('median extra query, storage',*[round(s.median(x[k]/x[t] for x in sub)*100,2) for k,t in
            [('k4_queries','requests'),('k4_bytes','stored'),('k12_queries','requests'),('k12_bytes','stored')]])
    save(which,rows,out)

def assembly(out):
    rows=[]
    for case in ['metal','pair','magnet']:
        for mode in ['dense','standard']:
            b,a=[read(f'mono/{case}-{mode}-{k}.json') for k in ('base','fast')]
            assert b['gate'] and a['gate'] and b['digest']==a['digest']==sha(np.load(f'mono/{case}-{mode}-fast.npy',allow_pickle=False))
            assert len(b['batches'])==len(a['batches'])==4
            assert all((x['b'],x['x'],x['cols'])==(z['b'],z['x'],z['cols']) for x,z in zip(b['batches'],a['batches']))
            if mode=='dense':
                d=a['agreement'];r=a['batches']
                assert d['points']==722
                print(case,'dense vs compressed','%.3g %.3g %.3g'%(d['field'],max(x['eq'] for x in r),max(x['physical'] for x in r)))
            else:
                assert b['requests']==a['requests'] and b['irank']==a['irank'] and storage(a)==storage(b) and ranks(a)==ranks(b)
        if case=='magnet':continue
        for i in range(1,5):
            for arm in ['base','fast'] if i%2 else ['fast','base']:
                y=read(f'time/{case}-{arm}-1-{i}.json')
                assert y['gate'] and y['digest']==a['digest'] and y['requests']==a['requests']
                assert storage(y)==storage(a) and ranks(y)==ranks(a) and y['irank']==a['irank']
                rows.append(dict(case=case,rep=i,arm=arm,n=y['unknowns'],wall=y['seconds'],cpu=y['cpu'],assembly=y['stages']['hmatrix_assembly'],
                     factor=y['stages']['factorization'],condition=y['stages']['condition_estimation'],peak_mib=y['rss'],requests=y['requests'],
                     stored=storage(y),rank=ranks(y),inverse_rank=y['irank']))
        for key in ['wall','cpu','assembly','factor','peak_mib']:
            x,y=([r[key] for r in rows if r['case']==case and r['arm']==arm] for arm in ('base','fast'))
            print(case,key,'%.3f %.3f %.2f%%'%(s.median(x),s.median(y),100*(s.median(y)/s.median(x)-1)),sum(m<n for m,n in zip(y,x)))
    save('timing',rows,out)

def correction(out):
    rows=[]
    for tag in ('petal_850_752','ellipse'):
        for seed in ([33,36,47] if tag.startswith('petal') else [33,32,34,36]):
            x,y=[read(f'correction/{tag}-{seed}-k{k}.json') for k in (0,12)]
            assert x['initial']==y['initial'] and x['fetched']==y['fetched']
            a=read(f'native/{tag}-{seed}.json')
            if tag.startswith('petal'):assert abs(x['agreement']['field']-a['base']['field'])<1e-12
            for d in [x,y]:
                rows.append({k:v for k,v in d.items() if k not in ('weights','agreement','initial')}|d['agreement'])
    save('correction',rows,out)

def extra(out):
    rows=[]
    for case in ['metal','pair']:
        p=read(f'bench/{case}-panels.json')
        assert p['digest']==read(f'mono/{case}-standard-base.json')['digest']
        z=np.asarray(p['rows'])
        assert z.shape[1]==5 and z.min()>0
        x=z[:,1:3].sum(axis=1)
        y=z[:,3:].sum(axis=1)
        rows.append(dict(case=case,calls=len(x),panels=int(z[:,0].sum()),fast_wins=int((x>y).sum()),base_cpu=x.sum()/2e9,fast_cpu=y.sum()/2e9))
    save('panel',rows,out)
    rows=[]
    for rep in range(1,5):
        for arm in (('base','fast') if rep%2 else ('fast','base')):
            r=read(f'repeat/pair-{arm}-1-{rep}.json')
            x=read(f'time/pair-{arm}-1-{rep}.json')
            for key in ('gate','ops_digest','digest','requests','irank','unknowns'):
                assert r[key]==x[key]
            assert ranks(r)==ranks(x) and storage(r)==storage(x)
            rows.append(dict(rep=rep,arm=arm,wall=r['seconds'],cpu=r['cpu'],peak_mib=r['rss'],assembly=r['stages']['hmatrix_assembly'],factor=r['stages']['factorization']))
    for k in ['wall','cpu','assembly','factor','peak_mib']:
        a,b=([r[k] for r in rows if r['arm']==arm] for arm in ('base','fast'))
        print('repeat',k,'%.3f %.3f %.2f%%'%(s.median(a),s.median(b),100*(s.median(b)/s.median(a)-1)),sum(y<x for x,y in zip(a,b)))
    save('repeat',rows,out)

def generate(dest):
    conditions(dest);coating(dest);flux(dest,'flux');flux(dest,'native');assembly(dest);correction(dest);extra(dest)
if __name__=='__main__':
    dest=Path('tables');dest.mkdir()
    generate(dest)
