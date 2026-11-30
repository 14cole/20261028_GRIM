"""Independently compare final complex fields and re-aggregate original per-run records."""
import argparse
import json
from pathlib import Path
from statistics import median
import numpy as np

p=argparse.ArgumentParser()
p.add_argument('study',type=Path,nargs='?',default=Path(__file__).resolve().parent.parent)
p.add_argument('--output',type=Path,default=Path(__file__).resolve().with_name('verified.json'))
a=p.parse_args()
root=a.study.resolve()

def j(path):
    return json.loads(path.read_bytes())

def path_name(path):
    return path.relative_to(root).as_posix()

def arrays(path):
    with np.load(path,allow_pickle=False) as z:
        if path.suffix=='.grim':
            np.testing.assert_array_equal(z['polarizations'],['VV','HH'])
            np.testing.assert_array_equal(z['elevations'],[0])
            assert z['rcs_complex'].shape==(180,1,1,2)
            return z['azimuths'],z['rcs_complex'][:,0,0,:].T
        angle=next(key for key in ['angles','angles_deg'] if key in z)
        return z[angle],np.stack([z['TE'],z['TM']])

def cmp(x,y):
    alpha,f=arrays(x);beta,r=arrays(y)
    np.testing.assert_array_equal(alpha,beta)
    assert f.shape==r.shape==(2,180) and np.iscomplexobj(f) and np.iscomplexobj(r)
    assert np.isfinite(f).all() and np.isfinite(r).all() and len(np.unique(alpha))==180
    assert np.all(np.diff(alpha)==np.diff(alpha)[0]) and all(np.max(abs(r),axis=1)>0)
    err=np.abs(f-r)
    val=err.max(axis=1)/np.abs(r).max(axis=1)
    return dict(candidate=path_name(x),reference=path_name(y),TE=float(val[0]),TM=float(val[1]))

def pair_stats(d,stems,wall_key,memory_key,suffix):
    return dict(time_file=path_name(d/(stems[0]+suffix)),
                run_count=len(stems),
                process_seconds=median(j(d/(s+suffix))[wall_key] for s in stems),
                MiB=median(j(d/(s+'.json'))[memory_key] for s in stems))
ans={'peak_metric':'Maximum absolute complex difference / each reference channel maximum, across all 180 values. TE=VV; TM=HH.'}

d=root/'multipole/local/results'
maps={}
for layout,sub in [('six',24),('six_unique',16),('twenty',12)]:
    key=layout+'-15-';ref=d/(key+f'fine-l0-s{sub}-q40.npz')
    standard=key+'standard-l0-s8-q40'
    if layout=='twenty':
        test=key+'checked-l9-s16-q40-retry'
        attempts=j(d/'twenty-retry-accounting.json')['attempts']
        assert [x['exit']==0 for x in attempts]==[False,True]
        checkedcost=dict(process_seconds=sum(v['elapsed_process_s'] for v in attempts),
            MiB=max(v['peak_process_MiB'] for v in attempts),time_file=path_name(d/'twenty-retry-accounting.json'),run_count=1)
        stockcost=pair_stats(d,[standard],'elapsed_process_s','peak_MiB','.host.json')
        alt=key+'fine-l0-s8-q40'
    else:
        test=key+'checked-l9-s8-q40-r1'
        checkedcost=pair_stats(d,[key+f'checked-l9-s8-q40-r{i}' for i in (1,2,3)],'elapsed_process_s','peak_MiB','.host.json')
        stockcost=pair_stats(d,[standard+f'-r{i}' for i in (1,2,3)],'elapsed_process_s','peak_MiB','.host.json')
        standard+='-r1'
        alt=key+('fine-l0-s16-q40' if layout=='six' else 'fine-l0-s8-q40')
    maps[layout]=dict(checked=cmp(d/(test+'.npz'),ref),standard=cmp(d/(standard+'.npz'),ref),
        reference_change=cmp(d/(alt+'.npz'),ref),checked_cost=checkedcost,standard_cost=stockcost)
ans['local_maps']=maps
far=root/'multipole/local/results'
proxy=root/'multipole/proxy/results'
truth=far/'near-5-fine-l0-s24-q40.npz'
new_fields={}
for name in ('near-5-l7-s6-q32','near-5-l19-s6-q32','near-5-l48-s6-q48','near-5-l19-s12-q32',
             'near-5-l19-s24-q32','near-5-l19-s24-q48'):
    raw=proxy/(name+'.npz')
    rec=j(raw.with_suffix('.json'))
    new_fields[name]={'vs_fine':cmp(raw,truth),'condition_2norm_by_channel':rec['cond'],
                      'peak_process_MiB':rec['peak_MiB'],
                      'launch_to_exit_s':j(proxy/(name+'.host.json'))['elapsed_process_s']}
for name in ('near-5-map-l7-s6-q40','near-5-map-l19-s6-q40','near-5-map-l19-s6-q80'):
    raw=far/(name+'.npz')
    rec=j(raw.with_suffix('.json'))
    new_fields[name]={'vs_fine':cmp(raw,truth),'condition_2norm_by_channel':rec['condition'],
                      'peak_process_MiB':rec['peak_MiB'],
                      'launch_to_exit_s':j(far/(name+'.host.json'))['elapsed_process_s']}
new_fields['same_local_grid_L7_cross_method']=cmp(proxy/'near-5-l7-s6-q32.npz',far/'near-5-map-l7-s6-q40.npz')
new_fields['reference_change_s12_to_s24']=cmp(far/'near-5-fine-l0-s12-q40.npz',truth)
new_fields['moments_quadrature32_to48_at_local24']=cmp(proxy/'near-5-l19-s24-q32.npz',proxy/'near-5-l19-s24-q48.npz')
ans['scaled_moments']=new_fields
d=root/'localcorner/results'
corner={}
gapref=d/'twin5-ghost-s160-d0-q0.npz'
for variant in ['s3-d12-q8','s3-d12-q8-close24','s3-d12-q8-close0-face32','s3-d12-q8-close24-face32','s3-d18-q8-close24-face32','s3-d15-q8-close24-face48','s12-d12-q8-close24']:
    stem='twin5-rcip-'+variant
    corner[variant]=cmp(d/(stem+'.npz'),gapref)
corner['gap_reference_change']=cmp(d/'twin5-ghost-s112-d0-q0.npz',gapref)
for case,ref,stock in [('L','L5-ghost-s80-d0-q0','L5-stock-s1-d0-q0'),('Lwide','Lwide15-ghost-s27-d0-q0','Lwide15-stock-s1-d0-q0'),('twin','twin5-ghost-s160-d0-q0',None)]:
    row={}
    if stock:
        row['stock_fields']=cmp(d/(stock+'.npz'),d/(ref+'.npz'))
        stockdata=j(d/(stock+'.json'))
        row['stock_cost']=dict(process_seconds=j(d/(stock+'.time.json'))['process_wall_s'],
            MiB=stockdata.get('process_peak_mib',stockdata.get('peak_mib')),run_count=1)
    for mode in ('rcip','full'):
        stems=[k.name[:-len('.time.json')] for k in d.glob(f'pair-{case}-{mode}-*.time.json')]
        if not stems:continue
        stems.sort()
        row[mode]={'timing':pair_stats(d,stems,'process_wall_s','peak_mib','.time.json'),
                   'fields':cmp(d/(stems[0]+'.npz'),d/(ref+'.npz')),
                   'pass':j(d/(stems[0]+'.json'))['passed']}
    corner['pair_'+case]=row
for case,stem,ref,n in [('PEC_5GHz','L5-{}-s3-d12-q8','L5-ghost-s80-d0-q0',3),
                            ('dielectric_5GHz','die-{}-s3-d9-q8-n14','die-ghost-s64-d0-q0-n0',1)]:
    row={}
    for mode in ('full','rcip'):
        base=stem.format(mode)
        keys=[base+f'-r{i}' for i in (1,2,3)] if n==3 else [base]
        row[mode]={'timing':pair_stats(d,keys,'process_wall_s','process_peak_mib','.time.json'),
                   'fields':cmp(d/(keys[0]+'.npz'),d/(ref+'.npz'))}
    corner[case]=row
corner['resonant_square']=cmp(d/'square5p2996320000096-rcip-s4-d18-q9.npz',
                              d/'square5p2996320000096-ghost-s85-d0-q0.npz')
corner['false_acceptance_depth_change']=cmp(d/'twin5-rcip-s3-d18-q8.npz',d/'pair-twin-rcip-0.npz')
reported=j(d/'pair-twin-rcip-0.json')['changes']
np.testing.assert_allclose([corner['false_acceptance_depth_change'][p] for p in ('TE','TM')],
                           [reported[p] for p in ('TE','TM')],rtol=1e-8,atol=1e-14)
ans['local_corner']=corner

d=root/'cfie'
cfie={}
times=j(d/'matched/results.json')
for case,ref in [('root',d/'reference/square_lossless_core_1.npz'),('notch',d/'withheld/notch-ghost-5-48.npz'),('gap',d/'withheld/gap-ghost-5-48.npz')]:
    row={}
    for method in ('stock','pair'):
        observations=[v for v in times if v['case']==case and v['method']==method]
        path=d/'matched'/f'{case}-{method}-1'
        if method=='stock':name=sorted(path.glob('*.npz'))[0] if list(path.glob('*.npz')) else next(path.glob('*.grim'))
        else:
            levels=path/f'{case}-1'
            name=next((levels/'1').glob('*.npz'))
            row['pair_change']=cmp(next((levels/'0').glob('*.npz')),name)
        if method=='pair':
            recorded=j(path/'summary.json')[0]['both_changes_within_1e3']
            decision=all(row['pair_change'][pol]<=1e-3 for pol in ('TE','TM'))
            assert recorded==decision
            row['two_grid_accepted']=decision
        row[method]={'fields':cmp(name,ref),'time_file':path_name(d/'matched/results.json'),
                     'process_seconds':median(v['total_s'] for v in observations),
                     'tree_RSS_MiB':median(v['sum_rss_mib'] for v in observations),'run_count':len(observations)}
    if case=='gap':
        row['quadrature_only_1x']=cmp(d/'withheld/gap-cfie-5-40-g2-x1-lap.npz',ref)
        row['quadrature_only_32x']=cmp(d/'withheld/gap-cfie-5-40-g2-x32-lap.npz',ref)
    cfie[case]=row
ans['combined_field']=cfie
airfoil={}
d=root/'airfoil'
for f in (5,15):
    for density in (24,48,96):
        folder=d/'matrix'/f'{f}-{density}'
        row=cmp(folder/'fields.npz',d/'refs'/f'airfoil{f}.grim')
        r=j(folder/'run.json'); np.testing.assert_allclose([row[k] for k in ('TE','TM')],
                [r['channels'][k]['error_to_shipping'] for k in ('TE','TM')],rtol=1e-12)
        row.update(seconds=r['wall_s'],RSS_MiB=r['rss_mib'],nodes=r['grid_nodes'],time_file=path_name(folder/'run.json'))
        airfoil[f'{f}GHz_{density}ppw']=row
ans['fdfd_airfoil']=airfoil
a.output.write_text(json.dumps(ans,indent=2)+'\n')
