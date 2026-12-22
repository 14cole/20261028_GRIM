"""Additional physics and performance provenance checks."""
import json
def check(read,out,records):
    primary={(r['key'],r['tag']):r for r in records}
    rejected=read('excluded.json')
    ids={(z['key'],z['tag']) for z in rejected}
    assert len(rejected)==len(ids) and len(ids) in (0,24)
    assert ids=={(k,t) for (k,t),v in primary.items() if v.get('replayed')}
    if ids:
        wanted=set()
        for k,j in [('loose',2),('notch',2),('magnet',2),('islands',1),('shield',1),('offset',2)]:
            for arm in ['joint','stock']:wanted.add((k,'timecompressed'+arm+str(j)))
        for j in range(3):
            for arm in ('stock','radial','joint','stream'):wanted.add(('freshstrips','timecompressed'+arm+str(j)))
        assert wanted==ids
        for z in rejected:
            y=primary[z['key'],z['tag']]
            assert z['started_ns']<y['started_ns'] and z['fields']==y['fields'] and z['scene']==y['scene']
    for k in ('offsetP2','finP3'):
        for mode in ('auto','compressed'):
            a,b=(primary[k,mode+arm] for arm in ('stock','joint'))
            assert a['batches']==b['batches'] and a['fields']==b['fields']
            assert not b['regular'].get('accepted') and not b['endpoint'].get('eligible')
    for k in ('notch','magnet','insert','loose'):
        for arm in ('stock','joint'):
            r=primary[k,'wide'+arm]
            assert r['threads']==4 and r['method']==arm
    s=read('series.json')
    assert len(s)==20
    for v in s:assert v['series_delta']<1e-12
    for t in ('ref','autostock','autojoint','compressedstock','compressedjoint'):
        err=[max(v['err']) for v in s if v['tag']==t and v['case']!='extreme']
        print(t,'series',err)
        assert len(err)==3 and err[2]<err[1]<err[0]
    b=read('bistatic.json')
    assert len(b)==8
    for k,u in b.items():
        assert u['error']['peak']<=1e-10
        for arm in ('stock','joint'):
            assert min(u[arm]['scatter_extinction_min'])>0
            assert max(u[arm]['scatter_extinction_max'])<=1.00001
    print('bistatic worst',max(z['error']['peak'] for z in b.values()))
    rr=[]
    for k in ('metal','magnet','pair','coat'):
        ref=read('null-'+k+'-stock-dense.json')['digest']
        for mode in ('dense','compressed'):
            for arm in ('stock','joint'):
                rec=read('null-'+k+'-'+arm+'-'+mode+'.json')
                assert rec['reference']==ref and rec['minimum']<1e-5 and rec['dark']>0
                rr.append(rec)
    print('null worst',*[max(v[x] for v in rr) for x in ('peak','max_dark','db','phase')])
    for t,n in [('stock',188),('joint',188),('checks',3)]:
        body=(out/(t+'.txt')).read_text()
        assert 'Ran %s tests'%n in body and '\nOK\n' in body
    assert max(read('kernel.json')['maxima'])<1e-12
    guarded=read('guarded.json')
    expected={(k,0) for k in ('contrast100','ecc','loss','stack','extreme','cyl384','cyl768')}
    expected.update({('contrast100',j) for j in (2,4)})
    assert len(guarded)==9 and {(r['case'],r['seed']) for r in guarded}==expected
    for r in guarded:
        ref=primary[r['case'],'ref']
        assert r['reference']==ref['fields'] and all(r[x]==ref[x] for x in ('n','mesh','scene'))
        for arm in ('prior','joint'):
            a=r[arm]
            assert a['eq_miss']==a['p_miss']==a['misses']==0
            assert max(a['max_physical'],a['max_eq'])<=1e-12 and a['peak']<=1e-10
    print('guarded peaks',*[max(q['joint'][k] for q in guarded) for k in ('max_physical','max_eq','peak')])
    rows=read('pebbles.json')
    arms={x['arm']:x for x in rows}
    assert len(rows)==9 and set(arms)=={'compressedstock','compressedjoint','radial','stream','baseRhs','jointRhs','weighted','weightedJoint','denseJoint'}
    for tag,r in arms.items():
        if tag.startswith('compressed'):
            t=primary['pebbles','ref']['comparisons'][tag]
            assert all(r[k]==t[k] for k in t) and r['fields']==primary['pebbles',tag]['fields']
        assert r['n']==primary['pebbles','ref']['n']
        assert r['misses']==len(r['missed']) and r['peak']==max(r['vv'],r['hh'])
        assert all(((j,1) in map(tuple,r['missed']))==(x>1e-10) for j,x in enumerate(r['hh_241_244'],241))
        assert (r['p_miss']>0)==(r['physics']>1e-12) and (r['eq_miss']>0)==(r['equilibrated']>1e-12)
    print('two-body field misses',[(k,x['misses']) for k,x in arms.items()])
    additional=read('seed-check.json')
    names={'base','joint','stream','radial','weighted','weightedJoint'}
    assert len(additional)==12
    for seed in (2,4):
        subset=[r for r in additional if r['seed']==seed]
        assert {r['arm'] for r in subset}==names and len(subset)==6
        assert subset[0]['seeds'] and all(r['seeds']==subset[0]['seeds'] for r in subset)
        for r in subset:
            assert r['reference']==primary['pebbles','ref']['fields'] and r['backend']=='cpu_hmatrix'
            assert r['misses']==len(r['missed']) and r['peak']==max(r['vv'],r['hh'])
            assert all(((j,1) in map(tuple,r['missed']))==(x>1e-10) for j,x in enumerate(r['hh_241_244'],241))
            assert (r['p_miss']>0)==(r['physics']>1e-12) and (r['eq_miss']>0)==(r['equilibrated']>1e-12)
        print('two-body additional seed',seed,[(r['arm'],r['misses']) for r in subset])
