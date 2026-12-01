"""Independently rescore the saved operator and 180-angle receipts at d633b9e."""
import argparse
import json
from itertools import product
from pathlib import Path
from statistics import median

import numpy as np

parser = argparse.ArgumentParser()
parser.add_argument('study', type=Path, help='directory containing Claude results/ at d633b9e')
parser.add_argument('output', type=Path)
args = parser.parse_args()
raw = args.study / 'results'
pols = ('TE', 'TM')

def receipt(name):
    return json.loads((raw / (name + '.json')).read_text())

def fields(name):
    with np.load(raw / (name + '.npz')) as bank:
        out = {}
        for pol in pols:
            a = bank[pol].copy()
            assert a.shape == (180,) and np.iscomplexobj(a) and np.isfinite(a).all()
            out[pol] = a
        return out

def diff(test, ref):
    return {p: float(np.abs(test[p] - ref[p]).max() / np.abs(ref[p]).max()) for p in pols}

def maximum(rows):
    return {p: max(v[p] for v in rows) for p in pols}

def span(values):
    return {'min': min(values), 'median': median(values), 'max': max(values)}

def same(values):
    assert all(v == values[0] for v in values), values
    return values[0]

def main_fixed(case):
    stem = 'time_' + case + '_'
    row = {}
    data = {}
    for method in ('shipping','nested'):
        jobs = [stem + method + '_' + str(i) for i in range(1,4)]
        records = [receipt(v) for v in jobs]
        times = [receipt(v + '.tree') for v in jobs]
        assert all(j['ok'] and j['degree'] == 1 and j['backend'] == 'cpu_hmatrix' for j in records)
        assert all(j['exit'] == 0 for j in times)
        data[method] = [fields(v) for v in jobs]
        assems = [j['assemblies'][0] for j in records]
        assert all(len(j['assemblies']) == 1 for j in records)
        phases = {}
        for phase in assems[0]['phases']:
            vals = [j['phases'][phase] for j in assems]
            phases[phase] = {k:same([x[k] for x in vals]) for k in ('queries','coefficients','panel_pairs')}
            phases[phase]['seconds'] = span([x['seconds'] for x in vals])
        wall = [v['wall_s'] for v in times]
        row[method] = dict(panels=same([j['panels'] for j in records]), unknowns=same([a['unknowns'] for a in assems]),
            wall_observations=wall, wall=span(wall), rss=span([t['tree_peak_mib'] for t in times]),
            query_entries=same([j['evaluated'] for j in assems]), query_panel_product=same([j['panel_pairs'] for j in assems]),
            sampled_rows_leaf_counts=[[c['sampled_rows'],c['sample_leaf_count']] for c in records[0]['compressed']],
            phases=phases, fallback_list_count=same([len(a.get('fallback_lists',[])) for a in assems]),
            max_field_spread=maximum([diff(a,b) for a,b in product(data[method], repeat=2)]))
        assert sum(s['coefficients'] for s in phases.values()) == row[method]['query_entries']
        assert sum(s['panel_pairs'] for s in phases.values()) == row[method]['query_panel_product']
    s,n = row['shipping']['wall'],row['nested']['wall']
    row['median_fraction_shorter'] = 1-n['median']/s['median']
    row['extreme_fraction_shorter'] = [1-n['max']/s['min'],1-n['min']/s['max']]
    row['wall_ranges_overlap'] = max(s['min'],n['min']) <= min(s['max'],n['max'])
    row['same_index_fraction_shorter'] = [1-b/a for a,b in zip(row['shipping']['wall_observations'],row['nested']['wall_observations'])]
    ship_far = row['shipping']['phases']['far']
    coupling = row['nested']['phases']['far_coupling']
    row['coupling_time_per_query_entry_ratio'] = ((coupling['seconds']['median']/coupling['coefficients']) /
        (ship_far['seconds']['median']/ship_far['coefficients']))
    row['field_difference_all_nine'] = maximum([diff(a,b) for a,b in product(data['nested'],data['shipping'])])
    return row

fixed = {c: main_fixed(c) for c in ('mixed24','mixed12','plain','shells')}
checks = {}
for f in sorted(raw.glob('*.json')):
    if f.stem == 'score' or f.name.endswith('.tree.json'): continue
    for a in receipt(f.stem).get('assemblies',[]):
        if not a.get('exhaustive'): continue
        x=a['exhaustive']; lists=x['lists']
        assert len({b['cluster'] for b in lists})==len(lists)
        npol=len(a['sampled_row_error'])
        per=[]
        for b in lists:
            cc=[b[f't{i}'] for i in range(npol)]
            t=max(range(npol),key=lambda i:cc[i]['worst_row_over_limit'])
            largest=cc[t]['worst_row_over_limit']
            per.append(dict(cluster=b['cluster'],level=b['level'],target=t,worst=largest,
                rows=b['m'], cols=b['w'],mean=cc[t]['mean_row_over_limit']))
        bad=[v for v in per if v['worst']>1]
        worst=max(v['worst'] for v in per)
        assert (len(lists),len(bad),worst) == (x['summary']['lists'],x['summary']['bad_lists'],x['summary']['worst_list_over_limit'])
        checks[f.stem]=dict(n=a['unknowns'], list_count=len(per), bad=bad,worst=worst,
            total_row_receipt=x['summary']['worst_total_row_error_over_limit'], observed_scaled=a['scaled_sampled_row_error'],
            observed_unscaled=a['sampled_row_error'],settings=a.get('constants'),rebuilt=len(a.get('fallback_lists',[])))

fine=fields('ref_p3_8')
ref=dict(coarse_boundary_vs_fine=diff(fields('ref_p3_5'),fine),nystrom_vs_fine=diff(fields('ref_ny'),fine),
    nystrom_air_guard=receipt('ref_ny')['guard'], p3_reference_quality=receipt('ref_p3_8')['quality_passed'])
for m in ('shipping','nested'):
    ref['fixed_' + m]=diff(fields('time_mixed24_'+m+'_1'),fine)
automatic={}
for m in ('shipping','nested'):
    name='auto_mixed24_'+m; r=receipt(name); t=receipt(name+'.tree')
    assert r['ok'] and r['certified'] and t['exit']==0
    automatic[m]=dict(panels=r['panels'],degree=r['degree'],unknowns=r['unknowns'],size_trajectory=[a['unknowns'] for a in r['assemblies']],
        sampled_rows_leaf_counts=[[c['sampled_rows'],c['sample_leaf_count']] for c in r['compressed']],
        vs_nystrom=diff(fields(name),fields('ref_ny')), entries=[a['evaluated'] for a in r['assemblies']],field_error=diff(fields(name),fine),wall=t['wall_s'],rss_mib=t['tree_peak_mib'])
aa,bb=fields('auto_mixed24_nested'),fields('auto_mixed24_shipping')
automatic['delta']=diff(aa,bb)
automatic['worst_angle_deg']={p:2*int(np.argmax(np.abs(aa[p]-bb[p]))) for p in pols}
fault={}
for f in sorted(raw.glob('fault_*.json')):
    j=receipt(f.stem); a=j['assemblies'][0]; faults=a['fault']
    assert j['ok']
    fault[f.stem]=dict(injections=len(faults),hits=sum(x['sampled_rows_hit'] for x in faults),faults=faults, backend=j['backend'],
        signed_status=('tile fallback' if j['backend']=='cpu_compressed' else 'retained hierarchy'),
        fallback_reasons=[c.get('hmatrix_fallback') for c in j['compressed']], measured_scaled=a.get('scaled_sampled_row_error'),
        residual=j['residual'],delta_shipping=diff(fields(f.stem),fields('time_mixed12_shipping_1')),
        delta_clean_nested=diff(fields(f.stem),fields('time_mixed12_nested_1')))
out=dict(fixed=fixed,checks=checks,reference=ref,automatic=automatic,fault=fault)
args.output.write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
