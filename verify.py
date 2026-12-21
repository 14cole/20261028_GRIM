"""Check the compact observations. No imports from the solver or any service."""
import hashlib,json,math
from pathlib import Path
r=Path(__file__).resolve().parent
def get(name):
    return json.loads((r/'raw'/(name+'.json')).read_text())
def check_event(e,observed):
    assert e['trigger_channel'] in ('TE','TM')
    assert len(e['failures'])==1
    assert e['entries']<=524288 and e['payload']<=e['bytes']
    assert e['total_entries']-e['entries']<=12*1024**2
    assert e['restored']==e['trigger']
    for key in ('trigger','calibration','1751','8147','restored'):
        assert set(e[key])=={'TE','TM'}
        assert max(max(v) for v in e[key].values())<=1e-11
    if observed:
        for v in e['audit']['channels'].values():
            b,a=v['before'],v['after']
            assert b['misses']>0 and max(b['maxima'])>1e-11
            assert a['misses']==0 and max(a['maxima'])<=1e-11
def main():
    if (r/'SHA256SUMS.txt').exists():
        rows=(r/'SHA256SUMS.txt').read_text().splitlines()
        for z in rows:
            digest,filename=z.split('  ',1)
            assert hashlib.sha256((r/filename).read_bytes()).hexdigest()==digest
        print('Hashed files',len(rows))
    total=0
    for f in range(1,11):
        a=get(f'screen{f}')
        assert a['freq']==f
        if f<=3:
            assert a['gate'] and a['route']=='cpu' and a['tests']==[]
            continue
        assert a['route']=='paired' and len(a['tests'])==18
        tests=a['tests']
        assert len(set(t['seed'] for t in tests))==18 and [t['seed'] for t in tests[-2:]]==[777,1108550776434041670]
        for t in tests:
            for p in ('TE','TM'):
                assert t[p][2]==(max(t[p][:2])>1e-11)
        rejected=sum(t['TE'][2] or t['TM'][2] for t in tests[:16])
        print(f,'GHz independent rejections',rejected,'of 16')
        assert rejected==(8 if f==8 else 0)
        total+=16
    assert total==112
    obs=get('paired-census')
    audit=obs['events'][0]['audit']
    assert audit['rows']==356
    bad=[]
    for label,num in [('TE',26),('TM',48)]:
        q=audit['channels'][label]
        assert q['before']['misses']==num and q['before']['norm']==q['after']['norm']
        bad.append(set(q['before']['positions']))
    inc=get('incidence')
    assert bad[0]<bad[1] and inc['draw_comparisons']==18
    a,b=inc['leaf']
    assert min(bad[1])>=a and max(bad[1])<b
    assert inc['probability']['TM']==len(bad[1])/(b-a)
    print('Chance for this block',inc['probability'])
    for record in (obs,get('paired-4t')):
        assert record['gate'] and record['backend']=='cpu_hmatrix' and record['n']==22794 and record['condition']<=1e6
        assert len(record['events'])==1
        e=record['events'][0]
        assert e['node']==140 and e['entries']==380564 and e['bytes']==12215120
        check_event(e,record is obs)
        assert record['fields']==obs['fields'] and len(record['comparisons'])==2
        for v in record['comparisons'].values():assert max(v['field'])<=1e-10 and not v['over']
        assert record['comparisons']['air-repair']['field'][1]==0.
    single=get('single-4t')
    assert single['gate'] and single['fields']==obs['comparisons']['air-repair']['hash']
    print('Single and paired timings',single['time'],get('paired-4t')['seconds'])
    rows=[]
    for case in ['offset','magnetic','lossy','oval','petal']:
        for mode in ['dense','plain','partner']+(['reverse'] if case=='offset' else []):
            row=get(case+'-'+mode)
            assert row['gates'] and row['condition']<=1e6
            if mode=='plain' and case=='petal':
                # This clean control exceeded the field target at six angles.
                assert row['over']==6 and max(row['field'])>1e-10
            else:assert row['over']==0
            assert [v['columns']for v in row['checks']]==[256,105]*2
            assert max(max(v['total'][:2]) for v in row['checks'])<=1e-12
            if mode in ['partner','reverse']:
                assert row['backend']=='cpu_hmatrix' and len(row['weights'])==1
                e=row['weights'][0]
                check_event(e,True)
                assert e['audit']['rows']==4*row['n']*row['degree']
                assert e['trigger_channel']==('TE' if mode=='reverse' else 'TM')
                rows.append(row)
    assert get('pristine-dense')['digest']==get('petal-dense')['digest']
    for seed in (7,777,1277):
        row=get(f'pristine-{seed}')
        assert row['over']==6 and row['gates'] and row['digest']==get('petal-plain')['digest']
        assert row['field'][0]>1e-10 and row['field'][1]<1e-10
    assert get('offset-partner')['digest']==get('offset-reverse')['digest']
    print('Same-mesh repaired columns',722*len(rows),'maximum field',max(max(v['field'])for v in rows))
    for mode,error in dict(cap='HMatrixRejected',storage='MemoryError',crc='OperatorIntegrityError',
                           cancel='InterruptedError',probe='HMatrixRejected',two='HMatrixRejected').items():
        ev,=get('offset-'+mode)
        assert ev['intact'] and ev['stop']==error
    m=get('account')
    assert m['guards']==19 and m['grid']['cases']==1750
    assert sum(v for k,v in m['grid'].items() if k!='cases')==m['grid']['cases']
    assert m['full_shortfall']==math.ceil(m['workspace']+1026377318.4)
    assert m['largest_prior_for_full']==8313057280-m['full_shortfall']
    assert m['cases'][0]['width']==0 and m['cases'][1]['width']==256
    for item in m['cases'][-19:]:assert item['added']==0
    for width,i in zip([1,2,64,128,255,256],range(8,20,2)):
        assert [m['cases'][i+j]['width']for j in [0,1]]==[width-1,width]
    print('Verified')
if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    main()
