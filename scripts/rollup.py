"""Join measured values to the same mesh's component forecasts. No solver imports."""
from pathlib import Path
import sys, csv, json
def records(path):
    with open(path, newline='') as f:return list(csv.DictReader(f))
def groups(label):
    if label.startswith('mag'):return 'series'
    if label in ('both','small','minute'):return 'move'
    if label in ('cross','pocket','margin'):return label
    return 'survey'
def rows(root):
    forecasts={(p['case'],p['floor']):p for p in records(root/'forecasts.csv')}
    for f in sorted(root.glob('jobs/*/comparisons.csv')):
        job=f.parent
        details={p['tag']:p for p in records(job/'details.csv')}
        for row in records(f):
            tag=row['tag']
            d=json.loads((job/'raw'/(tag+'.json')).read_text())
            variant=tag.split('-')[1].split('v')[0].rstrip('0123456789')
            floor='65' if variant in ('extra','pad') else '64'
            model=forecasts[d['case'],floor]
            op=d['operators']
            assert int(model['unknowns'])==d['dofs'] and model['snapshot']==d['snapshot']
            assert len(op)==int(model['channels'])==2
            c=[s['actual'] for s in d['calibration'] if not s['validation']]
            assert len(c)==1
            hierarchical=d['backend']=='cpu_hmatrix'
            if hierarchical:assert sum(c[0])==op[0]['sampled_rows']
            actual=max(x['retained_bytes'] for x in op)
            p=details[tag]
            metrics='dofs gate cond strict_ok physical scaled field vv hh field_miss num_miss db phase min_amp below requests storage_MiB rss_MiB cpu_s seconds rank irank'.split()
            yield dict(group=groups(job.name),tag=tag,backend=d['backend'],case=d['case'],variant=variant,seed=d['options']['fitseed'],validation=d['options']['seed'],
                **{k:row[k] for k in metrics},dense_cond=p['dense_condition'],dense_gate=json.loads((job/'raw'/(job.name+'-lu.json')).read_text())['gate'],
                VV_misses=p['VV_above_target'],HH_misses=p['HH_above_target'],assembly=p['assembly_s'],factor=p['factor_s'],
                coverage=' '.join(map(str,c[0])),samples=sum(c[0]),groups=len(c[0]),covered=sum(x>0 for x in c[0]),
                peak_operator_MiB=actual/2**20,model_MiB=int(model['operator_bytes'])/2**20,
                operator_ratio=actual/int(model['operator_bytes']) if hierarchical else '',inverse_rank_ratio=int(row['irank'])/int(model['inverse_rank']) if hierarchical else '',
                sampled_row_storage_bytes=op[0].get('sample_row_storage_bytes',''),solution_field_sha256=d['digest'])
if __name__=='__main__':
    values=list(rows(Path(sys.argv[1])))
    w=csv.DictWriter(sys.stdout,fieldnames=list(values[0]),lineterminator='\n')
    w.writeheader();w.writerows(values)
