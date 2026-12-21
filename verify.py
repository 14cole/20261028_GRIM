"""Verify supplemental measurements using the standard library. Run from a scratch copy."""
from results import *


def score():
    rows=timing()
    data=[r for cpu in range(4) for r in read('fixed%d.gz'%cpu)]
    for keys in (small,['lip','backed','insert','islands','loose'],['notch10','magnet10'],['p2']):
        block=[r for r in rows if r['case'] in keys]
        print('Group',keys)
        for k in ('elapsed','cold','assembly','operators','factor','rss'):
            vals=[r[k+'_pct'] for r in block]
            sums=[sum(r[k] for r in data if r['key'] in keys and r['arm']==a) for a in ['base','trial']]
            line=[k,round(median(vals),3),min(vals),max(vals)]
            if k in ('elapsed','cold'):
                line.extend([sum(r[k+'_wins'] for r in block),*sums])
                if len(keys)>2:
                    leave=[median(vals[:i]+vals[i+1:]) for i in range(len(vals))]
                    line.extend([min(leave),max(leave)])
            print(*line)


def confirm():
    source=prior()
    rows=[r for f in ('repeat.gz','repeat-insert.gz','repeat-ramp.gz') for r in read(f)]
    check(len(rows)==32,'confirmation count')
    for case in ('p2','islands','insert','ramp'):
        picks=[r for r in rows if r['key']==case]
        check([r['confirmation'] for r in picks]==[i//2 for i in range(8)],case)
        d=[]
        for a,b in zip(picks[::2],picks[1::2]):
            check(a['affinity']==b['affinity'] and {a['arm'],b['arm']}=={'base','trial'},case)
            if a['arm']=='trial':a,b=b,a
            for r in (a,b):
                check(r['rep']==r['confirmation']%3 and r['matches'] and r['gates'],case)
                t=source[case,r['rep']]
                check(r['digest']==digest(t) and match(r,t,'n condition backend fields'),case)
            check(a['sha']=='10f6f02dee62f943f3375be99eb6631632d930c93fd25695ab8cdf3846f62155' and
                  b['sha']=='ecba72d0f09081859eed29a8f05a34e5331ca9b2d9c3dfbf146b8622ecd1dcaf','confirmation hash')
            d.append(pct(a['elapsed'],b['elapsed']))
        print(case,'confirmation',d,median(d))

def verify_blocks():
    source=prior()
    path=Path('safe-series.json')
    check(path.read_bytes()==(pin/'base-series.json').read_bytes(),'series')
    cylinders=json.loads(path.read_bytes())
    check(len(cylinders)==8 and all(r['order'] is None or min(r['order'])>1.9 for r in cylinders),'order')
    tables=[]
    for i,arms in enumerate(['original wide','wide fold unroll','original fold guard','safe'],1):
        entries=list(read('micro%d.gz'%i))
        check(len(entries)==12 and {(x['q'],x['length'],x['kt']) for x in entries}==
            {(q,v,k) for q in [5,7] for v in [.001,.02,.12] for k in [True,False]},'micro coverage')
        for r in entries:
            times=r['times']
            check(list(times)==['main']+arms.split(),'arm')
            for a,t in times.items():
                check(min(t)>0 and len(t)==6,'times')
                if a=='main':continue
                tables.append(dict(run=i,arm=a,q=r['q'],length=r['length'],kt=r['kt'],
                    base_ms=1000*median(times['main']),trial_ms=1000*median(t),
                    pct=pct(median(times['main']),median(t))))
    write('micro.csv',tables)
    for case in ('notch10','magnet10','prism','loose','p2','insert','backed','ramp','islands'):
        r=json.loads(Path('probe-'+case+'.json').read_bytes())
        check(r['case']==case and r['digest']==digest(source[case,0]),case)
        check(0<=r['vector_pairs']<=r['eligible']<=r['pairs'] and r['calls']>0 and r['bytes']>0,case)
        check(25*r['vector_pairs']<=r['vector_points']<=min(49*r['vector_pairs'],r['points']),case)
        if case in ('p2','ramp'):check(not r['eligible'],'unexpected acceleration')
        print(case,'vectorized % of points',100*r['vector_points']/r['points'])


def split():
    out=[]
    for case in ('insert','backed','contrast','contrast40'):
        modes=['standard','tail','weighted','fit']
        extra=case.startswith('contrast')
        if extra:modes.append('both')
        raw={r['tag']:r['sample'] for base in (['extra','fits'] if extra else ['fits']) for r in read(base+'-'+case+'.gz')}
        if extra:
            second=list(read('extra-'+case+'.gz'))[-1]['sample']
            for x,y in zip(raw['ref']['batches'],second['batches']):
                check(match(x,y,'b x shape'),case)
                x.update(y)
        rows=list(read('split.gz' if case=='contrast' else 'split-'+case+'.gz'))
        check([r['tag'] for r in rows]==modes+['ref'],case)
        for r in rows:
            tag=r['tag']
            sample=r['sample']
            orig=raw[tag if tag=='ref' else tag+'0']
            check(match(sample,orig,'fields mesh n scene quality rhs condition factors'),case)
            check(len(sample['batches'])==len(orig['batches']),case)
            for a,b in zip(sample['batches'],orig['batches']):
                check(match(a,b,'b x shape'),case)
                if tag=='ref':
                    for mode in modes:
                        check(match(a[mode]['total'],b[mode+'0'],'physical eq e_over'),[case,mode])
        batches=rows[-1]['sample']['batches']
        for mode in modes:
            row=dict(case=case,mode=mode)
            for k in ('total','retained','operator'):
                for e in ('physical','eq','e_over'):
                    row[k+'_'+e]=(sum if e=='e_over' else max)(a[mode][k][e] for a in batches)
            out.append(row)
    write('split.csv',out)


def challenge():
    original={r['tag']:r['sample'] for r in read('extra-contrast.gz')}
    summary=[]
    for f in ('split','direct','correction'):
        data={r['tag']:r for r in read(f+'.gz')}
        truth=data['ref']['sample']
        check(match(truth,original['ref'],'fields n mesh scene quality rhs'),f)
        for k in ('weighted','both'):
            sample=data[k]['sample']
            control=original[k+'0']
            check(match(sample,control,'n scene mesh condition backend quality seeds'),k)
            check(sample['rhs']==(722 if f=='direct' else 80),k)
            check(len(control['factors'])==len(sample['factors'])==2,k)
            for a,b in zip(control['factors'],sample['factors']):
                check(match(a,b,'retained_bytes max_rank geometry_coefficients inverse validation_seed'),k)
            check(len(sample['batches'])==len(truth['batches'])==len(control['batches'])==4,k)
            for a,b in zip(sample['batches'],control['batches']):
                check(match(a,b,'b shape'),k)
            if f=='correction':
                check([r['x'] for r in sample['before']]==[b['x'] for b in control['batches']],k)
            v=(list(read('extra-contrast.gz'))[-1]['fields'][k+'0'] if f=='split' else data['ref']['fields'][k])
            batch=[b[k] for b in truth['batches']]
            summary.append(dict(method=f,fit=k,initial_solves=sample['rhs'],
                extra_columns=sum(i['ncols'] for i in sample.get('before',[])),
                correction_s=sum(i['seconds'] for i in sample.get('before',[])),
                physical=max(b['total']['physical'] for b in batch),
                eq=max(b['total']['eq'] for b in batch),
                retained_eq=max(b['retained']['eq'] for b in batch),
                operator_eq=max(b['operator']['eq'] for b in batch),
                e_over=sum(b['total']['e_over'] for b in batch),
                worst_field=max(v['field']),field_over=v['misses']))
    write('challenge.csv',summary)

if __name__=='__main__':
    score()
    confirm()
    verify_blocks()
    split()
    challenge()
