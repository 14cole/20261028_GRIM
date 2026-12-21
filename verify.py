"""Offline checks only. No numerical library, subprocess, solver or internet needed."""
from pathlib import Path
import hashlib,json,statistics
base=Path(__file__).resolve().parent
def get(f):
    return json.loads((base/'raw'/f'{f}.json').read_text())
def measure(x):
    return tuple(round(v,4) for v in [min(x),statistics.median(x),max(x)])
def check():
    a,b=get('prev'),get('g')
    assert len(a)==15 and set(a)==set(b)
    alerts=0
    for key,r in b.items():
        assert r['committed']==a[key]['committed'] and r['saved']==a[key]['saved']
        assert r['delivered']==a[key]['delivered']
        if r['error'] is None:
            assert key in ('none','hhclean','restart') and r['gate']
            assert all(a[key][x]==r[x] for x in ('fields','order','count'))
            continue
        assert r['error_class']==a[key]['error_class']
        if r['same'] is not None:assert r['same']
        assert r['saved']==([1.] if key=='second' else [])
        assert r['published']==(40 if key=='second' else 0)
        if key=='before':
            assert not r['delivered'] and not r['notes'] and r['discard'] is None
        else:
            alerts+=1
            assert r['discard']==(1.1 if key=='second' else 1.)
            assert 'Discard all uncommitted' in ' '.join(r['notes'])
    assert alerts==11
    r=get('resume')
    assert r['failed']['saved']==[1.] and r['failed']['discard']==1.1
    assert r['resume']['seen']==[1] and not r['hot']['seen']
    for k in ('fields','order','checkpoint'):
        assert r['hot'][k]==r['resume'][k]==r['cold'][k]
    print('Discard notes',alerts,'checkpoint resume OK')
    for label in ['prev','g']:
        rows=[get(p.stem) for p in (base/'raw').glob('clean-*-'+label+'.json')]
        assert len(rows)==3 and all(row['fields']==b['none']['fields'] and row['gate'] for row in rows)
        print('Stream',label,measure([r['wall'] for r in rows]),measure([r['peak'] for r in rows]))
    for name,num in [('target',9),('unit',204)]:
        txt=(base/'raw'/f'{name}.txt').read_text()
        assert f'Ran {num} tests' in txt and 'OK' in txt
    audit=[]
    for name in ('grain','petal','oval','lossy','dual','circle','medium'):
        dense=get(name+'-dense')
        for arm in ['plain','two']+(['three'] if name=='grain' else []):
            row=get(name+'-'+arm)
            assert row['gates'] and row['condition']<=1e6 and row['backend']=='cpu_hmatrix'
            assert row['over']==0 and max(row['field'])<1.e-10
            assert [q['columns'] for q in row['checks']]==[256,105]*2
            assert len(row['weights'])==2
            for q in row['checks']:
                assert max(q['total'][:2])<1e-12 and q['total'][2:]==[0,0]
            if arm=='plain':assert all(not ev['repaired'] for ev in row['weights'])
            else:
                for ev in row['weights']:
                    assert ev['repaired'] and 0<ev['entries']<=524288 and ev['coverage']>=.8
                    assert sorted(ev['damaged'])==sorted(ev['selected']) and len(ev['selected'])==(2 if arm=='two' else 3)
                    assert max(ev['initial'])>1e-11 and max(max(z)for z in ev['checks'].values())<=1e-11
                    assert ev['checks']['original']==ev['checks']['restored']
                audit.append(row)
            if name=='circle':
                assert max(abs(x-y)for x,y in zip(row['series']['error'],dense['series']['error']))<1e-10
    for stem in ('mesh-272-two','mesh-544-two','trim-test'):
        row=get(stem)
        assert row['gates'] and row['backend']=='cpu_hmatrix' and row['condition']<=1.e6
        assert row['over']==0 and max(row['field'])<1.e-10 and len(row['weights'])==2
        assert [a['columns']for a in row['checks']]==[256,105]*2
        assert all(max(c['total'][:2])<=1.e-12 for c in row['checks'])
        for ev in row['weights']:
            assert ev['repaired'] and sorted(ev['selected'])==sorted(ev['damaged']) and len(ev['selected'])==2
            assert max(ev['initial'])>1.e-11 and max(max(z) for z in ev['checks'].values())<=1e-11
            assert ev['checks']['original']==ev['checks']['restored']
        audit.append(row)
    assert get('trim-test')['digest']==get('grain-two')['digest']
    for i in (0,1):
        errors=[]
        for name in ('mesh-272','circle','mesh-544'):
            d=get(name+'-dense')['series']['error'][i]
            u=get(name+'-two')['series']['error'][i]
            assert abs(d-u)<1.e-10
            errors.append(u)
        assert 3.8<errors[0]/errors[-1]<4.2
    print('Repaired columns',722*len(audit),'worst physical / equilibrated / field',
          *[max(q['total'][i] for r in audit for q in r['checks']) for i in [0,1]],
          max(max(r['field']) for r in audit))
    for name,why in dict(single='Decline',four='Decline',entrycap='Decline',lowram='MemoryError',
                         cancel='InterruptedError',crc='OperatorIntegrityError',holdout='HMatrixRejected').items():
        item=get('grain-'+name)
        assert item['rollback'] and item['stop']==why and not item['repaired']
    assert get('grain-plain')['digest']==get('recover-stock')['digest']
    for label in ['recover','medium']:
        x=get(label+'-reject')
        assert x['backend']=='cpu_compressed' and x['gates'] and x['over']==0
        assert all(max(c['total'][:2])<=1e-12 for c in x['checks'])
    timed=[get('time-'+str(i)) for i in range(1,13)]
    for arm in ('stock','plain','reject','two'):
        rows=[row for row in timed if row['case']==arm]
        expected=get('medium-'+('plain' if arm=='stock' else arm))
        assert len(rows)==3 and all(row['digest']==expected['digest'] and row['gates'] for row in rows)
        print('Timed',arm,'wall, RSS, assembly, factor',measure([r['wall'] for r in rows]),
              measure([r['rss'] for r in rows]),*[measure([r['stages'][k] for r in rows]) for k in ('compressed_assembly','factorization')])
    assert len(get('observer'))==31
    for name in ('nested','foil'):
        rows=[get(f'spool-{name}-{i}') for i in range(1,6)]
        assert len(set(r['hash'] for r in rows))==1 and all(r['solutions']==rows[0]['solutions'] for r in rows)
        for r in rows:
            if r['arm']!='trace':
                assert not r['events']
                continue
            x,m,y=r['events']
            assert m['event']=='restore' and m['returned']
            for s in (x,y):
                assert s['owned'] and s['outcome']=='returned' and s['overlap_bytes'] is None
                assert s['width_before']==s['width_after']==32
        print('Spool',name,'plain and traced',*[measure([r['wall']for r in rows if r['arm']==key]) for key in ('disk','trace')])
    print('Observations verified')
if __name__=='__main__':
    assert __debug__
    if (base/'SHA256SUMS.txt').exists():
        lines=(base/'SHA256SUMS.txt').read_text().splitlines()
        for entry in lines:
            sha,path=entry.split('  ',1)
            assert hashlib.sha256((base/path).read_bytes()).hexdigest()==sha,path
        print('Checksums',len(lines))
    check()
