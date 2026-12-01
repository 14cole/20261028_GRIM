"""Read-only reproducibility checks from the extracted archive. Python 3.10+ and NumPy."""
import argparse
import hashlib
import json
from pathlib import Path
from statistics import median

import numpy as np

def record(path):
    return json.loads(path.read_text())

def field(path):
    with np.load(path) as z:
        if 'angles' in z:
            np.testing.assert_array_equal(z['angles'], 2*np.arange(180))
        arrays = np.stack([z[k] for k in ('TE', 'TM')])
    assert arrays.shape == (2,180) and np.iscomplexobj(arrays) and np.isfinite(arrays).all(),path
    return arrays

def difference(a,b):
    return (np.max(np.abs(a-b),axis=1)/np.max(np.abs(b),axis=1)).tolist()

def sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()

def claude(p):
    r=p/'claude'/'audits'/'claude-2026-12-01'/'sparse-assembly'/'results'
    primary=record(p/'replay'/'replay.json')
    out={}
    for case in ('mixed12','mixed24','plain','shells'):
        row={}; banks={}
        for method in ('shipping','nested'):
            sources=[r/f'time_{case}_{method}_{i}' for i in (1,2,3)]
            jobs=[record(x.with_suffix('.json')) for x in sources]
            money=[record(x.with_suffix('.tree.json')) for x in sources]
            assert all(t['exit']==0 for t in money)
            assert all(j['ok'] and j['backend']=='cpu_hmatrix' and len(j['assemblies'])==1 for j in jobs)
            ops=[j['assemblies'][0] for j in jobs]
            for a in ops:
                for name,attr in [('evaluated','coefficients'),('panel_pairs','panel_pairs')]:
                    assert a[name]==sum(ph[attr] for ph in a['phases'].values())
            counts=[(a['evaluated'],a['panel_pairs']) for a in ops]; assert len(set(counts))==1
            row[method]=dict(median_s=median(t['wall_s'] for t in money),median_MiB=median(t['tree_peak_mib'] for t in money),entries_support=counts[0])
            banks[method]=[field(x.with_suffix('.npz')) for x in sources]
        ratios=[difference(a,b) for a in banks['nested'] for b in banks['shipping']]
        row['largest_field_delta_TE_TM']=np.max(ratios,axis=0).tolist()
        np.testing.assert_allclose(row['largest_field_delta_TE_TM'],list(primary['fixed'][case]['field_difference_all_nine'].values()))
        row['wall_fraction_shorter']=1-row['nested']['median_s']/row['shipping']['median_s']
        assert 0<row['wall_fraction_shorter']<.2 and row['nested']['entries_support'][1]>row['shipping']['entries_support'][1]
        out[case]=row
    for label,q in primary['checks'].items():
        op=record(r/(label+'.json'))['assemblies'][0]
        ratios=[max(v['worst_row_over_limit'] for k,v in block.items() if k.startswith('t') and k[1:].isdigit()) for block in op['exhaustive']['lists']]
        assert sum(x>1 for x in ratios)==len(q['bad']) and max(ratios)==q['worst']
    return out

def faults(p):
    r=p/'fault'/'results'
    base=field(r/'dense-0.npz')
    bnd=field(r/'reference-56.npz')
    vol=field(p/'fault'/'volume_results'/'p4-14.npz')
    assert max(difference(bnd,vol))<2e-5
    rows={}
    for tag in ('none-0','list-hidden-10','list-hidden-10000','hidden-1','hidden-20','sampled-1','list-sampled-10000'):
        src=record(r/(tag+'.json'));f=field(r/(tag+'.npz'))
        assert src['published'] and src['quality_gate']['passed']
        row=dict(same_mesh=difference(f,base),P3=difference(f,bnd),FEM=difference(f,vol),backend=src['linear_backend'],gate=src['operators'][0]['gate'])
        if 'sampled' in tag:
            assert src['hmatrix_fallback'] and row['backend']=='cpu_compressed' and max(row['same_mesh'])<1e-11
        else:
            assert not src['hmatrix_fallback'] and row['backend']=='cpu_hmatrix' and not src['injection']['row_in_sample']
            row['withheld_180']=next(x['withheld'] for x in reversed(src['exact_residuals']) if x['cols']==180)
        rows[tag]=row
    assert max(rows['none-0']['same_mesh'])<3e-12
    assert rows['list-hidden-10']['same_mesh'][0]<1e-10<1e-8<rows['list-hidden-10000']['same_mesh'][0]
    assert rows['list-hidden-10000']['FEM'][0]<1e-3
    for tag,lower in [('hidden-1',.003),('hidden-20',.06)]:
        assert rows[tag]['gate']==rows['none-0']['gate']
        assert min(rows[tag][k][0] for k in ('same_mesh','P3','FEM'))>lower
        assert rows[tag]['withheld_180']>1e-5
    return rows

def dispatch(p):
    d=p/'nativecount'/'results';out={}
    c=record(d/'c-loop.json')['cases'];slots=0;spec=0
    for q in c:
        slots+=q['active_mask'];spec+=q['active_mask']*q['order']**2
        assert q['bitwise_match'] and q['loop_total']==slots and q['kernel_total']==spec
    out['compiled_validation_cases']=len(c)
    for case in ('shells','mixed'):
        out[case]={}
        for m in ('shipping','nested'):
            name=case+'_'+m
            ctr=record(d/(name+'.counts.json'));raw=record(d/(name+'.json'))
            sums=lambda k:sum(v.get(k,0) for v in ctr['by_phase_wavenumber'])
            visits=sums('abi_active_far')+sums('near_pairs')+sums('extra_near_D')
            support=sum(a['panel_pairs'] for a in raw['assemblies'])
            assert sums('abi_active_far')==sums('wrapper_active_far') and sums('abi_failed')==0
            distinct=sum(v['distinct_pair_count'] for v in ctr['distinct']);assert 0<distinct<=visits
            if case=='mixed':
                with np.load(d/(name+'.queries.npz')) as z:
                    assert z['values'][:,3].sum()==support and z['values'][:,4].sum()==visits
            summary=record(p/'nativecount'/'summary.json')[case][m]
            assert summary['rollup']['pair_visits']==visits and summary['archived_support']==support
            out[case][m]=dict(visits=visits,support=support,distinct=distinct,native_node_pairs=sums('abi_node_pairs'))
    return out

def automatic(p):
    r=p/'automatic'/'results'
    tags=('dense','shipping','nested','substitute')
    jobs={tag:record(r/(tag+'.json')) for tag in tags}
    for t,z in jobs.items():
        assert [(v['panels'],v['unknowns'],v['degree']) for v in z['rungs']]==[(1258,3501,2),(1258,5247,3)]
        assert z['metadata']['mesh_convergence_certified']
        np.testing.assert_array_equal(field(r/(t+'.npz')),field(r/(t+'-rung-1.npz')))
    assert len(jobs['dense']['operators'])==0
    out={}
    for i,n in enumerate((3501,5247)):
        f={t:field(r/f'{t}-rung-{i}.npz') for t in tags}
        row={'vs_dense':{t:difference(x,f['dense']) for t,x in f.items() if t!='dense'}}
        assert max(row['vs_dense']['shipping'])<1e-8 and min(row['vs_dense']['nested'])>1e-7
        assert max(row['vs_dense']['substitute'])<1e-8
        physical=jobs['nested']['operators'][i]['physical_mesh']
        source=record(p/'oracle'/'results'/f'p{i+2}_target-geometry.json')['physical_hashes']
        assert all(physical[k]==v for k,v in source.items())
        for t in ('shipping','nested','substitute'):
            op=jobs[t]['operators'][i]
            assert op['unknowns']==n and op['physical_mesh']==physical
            if t=='substitute':
                assert op['intervention']['clusters']==[9]
                if 'complete_far' not in op:continue
            blocks=op['complete_far']['blocks']
            bad=[b for b in blocks if np.max(b['max_error'])>1e-11]
            assert [b['cluster'] for b in bad]==([9] if t=='nested' else [])
            with np.load(r/f'{t}-rows-{n}.npz') as z:
                order=z['order'];sample=z['sampled_rows'];sums=z['normalized_far_row_errors']
                assert sha(order)==physical['order'] and sha(sample)==physical['sample']
                assert sums.shape==(2,2,n) and np.all(sums>=0) and np.isfinite(sums).all()
                agg=sums.max(axis=2);np.testing.assert_allclose(agg,op['complete_far']['aggregate'],rtol=1e-12,atol=0)
                sample_max=float(np.max(sums[:,:,sample]))
                row[t]=dict(lists=len(blocks),over_limit=[x['cluster'] for x in bad],max_far_sum=float(agg.max()),max_far_sum_on_samples=sample_max)
            if bad:
                for pol in (0,1):
                    with np.load(r/f'list-{n}-9-{pol}.npz') as z:
                        e=z['absolute_error']
                        physical_errors=e.sum(axis=1)/z['physical_norm']
                        scaled=(e*z['col_scale']).sum(axis=1)*z['row_scale']/z['scaled_norm']
                        # A separate exact reconstruction can change last digits at roundoff.
                        np.testing.assert_allclose([physical_errors.max(),scaled.max()],bad[0]['max_error'][pol],rtol=1e-5,atol=1e-14)
        out[str(n)]=row
    return out

def exact_oracle(p):
    """Rebuild absolute discrepancies from every subset of the implicated cluster."""
    od=p/'oracle'/'results';ad=p/'automatic'/'results';out={}
    for degree,n in ((2,3501),(3,5247)):
        rec=record(od/f'p{degree}_target.json')
        assert rec['cluster']==9 and rec['unknowns']==n
        prospective=record(ad/f'prospective-{n}.json')
        row={}
        with np.load(od/f'p{degree}_target.npz') as z:
            local=int(np.flatnonzero(z['tree_rows']==rec['target_tree_row'])[0])
            assert z['physical_rows'][local]==rec['physical_row']
            for ip,pol in enumerate(('TE','TM')):
                normalizer=None;stats={}
                bench=z[pol+'_dense']
                for label in ('list','shuffled','one_column','isolated'):
                    key=pol+'_'+label;ref=bench[local:local+1] if label=='isolated' else bench
                    delta=abs(z[key]-ref);j=rec['counts'][key]
                    np.testing.assert_allclose(delta.max(),j['maxabs'],rtol=1e-12,atol=0)
                    # Only the target block of the dense matrix is stored.
                    # Its complement's contribution to the normalization is metadata.
                    scale=float(delta.sum(axis=1).max()/j['worst_row_over_dense_norm'])
                    if normalizer is None:normalizer=scale
                    else:np.testing.assert_allclose(scale,normalizer,rtol=1e-11,atol=0)
                    stats[label]=float(delta.sum(axis=1).max()/normalizer)
                with np.load(ad/f'list-{n}-9-{ip}.npz') as bank:
                    np.testing.assert_array_equal(z['physical_rows'],bank['physical_rows'])
                    np.testing.assert_array_equal(z['physical_cols'],bank['physical_cols'])
                    a=bank['absolute_error'];w=a.shape[1]
                    for cols in (8,32):
                        q=next(v for v in prospective if v['cluster']==9 and v['k']==cols)
                        cc=np.floor((np.arange(cols)+.5)*w/cols).astype(int)
                        subtotal=float(a[:,cc].sum(axis=1).max()/(1e-11*bank['physical_norm']))
                        np.testing.assert_allclose([subtotal,subtotal*w/cols],q['statistics'][ip],rtol=1e-7,atol=1e-8)
                        stats['witness_subtotal_over_limit_'+str(cols)]=subtotal
                row[pol]=stats
        out[str(n)]=row
    return out

def tolerance(p):
    d=p/'tolerance';r=d/'results';s=record(d/'summary.json');out={}
    assert {k for k in s['records'] if k in ('p1-stock','p1-b10','p1-b8','p1-b6','auto-b8','auto-stock')}=={'p1-stock','p1-b10','p1-b8','p1-b6','auto-b8','auto-stock'}
    for g,item in s['prices'].items():
        tags=[t for t in s['records'] if t==g or t.startswith(g+'-r')]
        assert median(record(r/f'{t}.host.json')['wall_s'] for t in tags)==item['median']
    base=field(r/'p1-dense.npz');vol=field(r/'volume-15.npz')
    for tag,item in s['records'].items():
        j=record(r/(tag+'.json'))
        assert (j['list_tol'],j['operator_gate'],j['published'])==(item['list_tol'],item['gate'],item['published'])
        v=dict(published=j['published'],tol=j['list_tol'],gate=j['operator_gate'])
        if j['published']:
            b=field(r/(tag+'.npz'))
            assert j['metadata']['quality_gate']['passed'] and j['metadata']['linear_backend']==item['backend']
            v.update(backend=item['backend'],TE_TM_vs_dense=difference(b,base),TE_TM_vs_volume=difference(b,vol))
            np.testing.assert_allclose(v['TE_TM_vs_volume'],item['discrepancies']['volume-15'])
        else:
            assert not (r/(tag+'.npz')).exists() and j['error'];v['reason']=item['reason']
        blocks=[b for op in j['operators'] for ex in op['exhaustive'] for b in ex['lists']]
        if blocks:
            v['bad_release']=sum(max(b['max'],b['scaled'])>1e-11 for b in blocks)
            v['bad_research_gate']=sum(max(b['max'],b['scaled'])>j['operator_gate'] for b in blocks)
            assert v['bad_release']==item['exhaustive']['failed_release'] and v['bad_research_gate']==item['exhaustive']['failed_gate']
        if '-r' not in tag:out[tag]=v
    return out

def large(p):
    r=p/'large'/'results';out={}
    trials=('base1','mid1','loose1','mid2','base2')
    base=field(r/'base1.npz')
    original=p/'claude/audits/claude-2026-12-01/sparse-assembly/results'
    refs={name:field(original/(name+'.npz')) for name in ('ref_p3_8','ref_ny','time_mixed24_shipping_1')}
    for name in trials:
        j=record(r/(name+'.json'));cost=record(r/(name+'.tree.json'))
        tol,gate={'base':(1e-12,1e-11),'mid':(3e-12,1e-11),'loose':(1e-10,1e-9)}[name.rstrip('12')]
        assert j['tol']==tol and j['gate']==gate and cost['exit']==0 and j['assembly'][0]['n']==13938
        v=dict(tol=tol,gate=gate,first_entries=j['assembly'][0]['stats'][0]['entries'],build_tolerances=[b['tol'] for b in j['assembly']],published=j['published'],seconds=cost['wall_s'],peak_MiB=cost['tree_peak_mib'])
        if j['published']:
            assert j['metadata']['quality_gate']['passed']
            ff=field(r/(name+'.npz'))
            factors=j['metadata'].get('compressed_factors') or []
            v.update(backend=j['metadata']['linear_backend'],residual=j['metadata']['residual_norm_max'],vs_base=difference(ff,base),
                     vs_reference={k:difference(ff,b) for k,b in refs.items()},
                     fallback_reasons=[ex['hmatrix_fallback'] for f in factors for ex in (f,f.get('compressed') or {}) if ex.get('hmatrix_fallback')],
                     sampled_backward_errors=[f.get('max_sampled_backward_error') for f in factors],
                     builds=len(j['assembly']))
            assert max(v['vs_reference']['ref_p3_8'])<1e-3 and max(v['vs_reference']['ref_ny'])<1e-3
        else:
            assert j['error'] and not (r/(name+'.npz')).exists(); v['error']=j['error']
        out[name]=v
    for prefix in ('base','mid'):
        a,b=(out[prefix+i] for i in ('1','2'))
        assert a['published']==b['published'] and a['build_tolerances']==b['build_tolerances']
        if a['published']:
            np.testing.assert_array_equal(field(r/(prefix+'1.npz')),field(r/(prefix+'2.npz')))
        out[prefix+'_median_s']=median([a['seconds'],b['seconds']])
    for name in ('audit-mid','audit-loose'):
        out[name]=audit_rows(r,name,13938)
    return out

def audit_rows(r,name,n):
    j=record(r/(name+'.json')); assert j['n']==n
    bad=lambda tol:sum(float(np.max(x['maxima']))>tol for x in j['maxima'].values())
    assert bad(1e-11)==int(j['bad_release']) and bad(j['gate'])==int(j['bad_experimental'])
    with np.load(r/(name+'.npz')) as z:
        a=z['row_error'];assert a.shape==(2,2,n) and np.isfinite(a).all() and np.all(a>=0)
        np.testing.assert_allclose(a.max(axis=2),j['aggregate'],rtol=1e-13,atol=0)
        sample=z['sample']
        by_row=a.max(axis=(0,1))
        return dict(initial_tol=j['tol'],initial_gate=j['gate'],bad_release=bad(1e-11),bad_experimental=bad(j['gate']),
                    max_aggregate=float(a.max()),max_aggregate_on_samples=float(a[:,:,sample].max()),
                    n_rows_above_release=int(np.count_nonzero(by_row>1e-11)),sampled_rows_above_release=int(np.count_nonzero(by_row[sample]>1e-11)),
                    n_rows_above_experimental=int(np.count_nonzero(by_row>j['gate'])),sampled_rows_above_experimental=int(np.count_nonzero(by_row[sample]>j['gate'])),
                    gate_rejections=j['gate_rejections'])

def airfoil(p):
    r=p/'large'/'results';dense=field(r/'foil-dense.npz');out={}
    for tag,tol,gate in [('base',1e-12,1e-11),('mid',3e-12,1e-11),('loose',1e-10,1e-9),('dense',1e-12,1e-11)]:
        name='foil-'+tag;j=record(r/(name+'.json'));t=record(r/(name+'.tree.json'))
        assert (j['tol'],j['gate'],t['exit'])==(tol,gate,0)
        if tag!='dense': assert j['assembly'][0]['n']==1966
        else: assert not j['assembly']
        v=dict(tol=tol,gate=gate,published=j['published'],wall_s=t['wall_s'],peak_MiB=t['tree_peak_mib'],build_tolerances=[a['tol'] for a in j['assembly']])
        if j['published']:
            m=j['metadata'];assert m['dense_largest_system']==1966 and m['panel_count']==638 and m['quality_gate']['passed']
            v.update(backend=m['linear_backend'],same_mesh_difference=difference(field(r/(name+'.npz')),dense),
                     fallback_reasons=[ex['hmatrix_fallback'] for f in (m.get('compressed_factors') or []) for ex in (f,f.get('compressed') or {}) if ex.get('hmatrix_fallback')])
        else:
            assert j['error'] and not (r/(name+'.npz')).exists();v['error']=j['error']
        out[tag]=v
    for name in ('foil-audit-mid','foil-audit-loose'):out[name]=audit_rows(r,name,1966)
    return out

def pricing(p):
    r=p/'pricing'/'results'; raw=p/'claude/audits/claude-2026-12-01/sparse-assembly/results'
    groups={}
    for i,(method,setup) in enumerate((('shipping','off'),('nested','off'),('shipping','on'),('nested','on'),('nested','off'),('shipping','off')),1):
        name=f'{i}-{method}-{setup}';j=record(r/(name+'.json'));t=record(r/(name+'.tree.json'))
        assert t['exit']==0 and j['ok'] and j['degree']==1 and j['unknowns']==7014 and j['backend']=='cpu_hmatrix'
        f=field(r/(name+'.npz'));ref=field(raw/f'time_mixed12_{method}_1.npz')
        assert max(difference(f,ref))<1e-8
        groups.setdefault(method+'_'+setup,[]).append(dict(s=t['wall_s'],cpu=t['cpu_s'],peak_MiB=t['rss_mib'],field_change=difference(f,ref)))
    return {k:dict(count=len(v),median_wall_s=median(a['s'] for a in v),median_CPU_s=median(a['cpu'] for a in v),
                   median_peak_MiB=median(a['peak_MiB'] for a in v),max_vs_archived_by_channel=np.max([a['field_change'] for a in v],axis=0).tolist()) for k,v in groups.items()}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path(__file__).resolve().parent)
    sections={s.__name__:s for s in (claude,faults,dispatch,automatic,exact_oracle,tolerance,pricing,large,airfoil)}
    p.add_argument('--section',action='append',choices=list(sections))
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    out={k:sections[k](args.root) for k in (args.section or sections)}
    data=json.dumps(out,allow_nan=False,indent=2)+'\n'
    if args.output:args.output.write_text(data)
    else:print(data,end='')

if __name__=='__main__':main()
