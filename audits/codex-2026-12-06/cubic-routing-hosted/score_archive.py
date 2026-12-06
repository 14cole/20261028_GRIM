"""Re-score archived TE/TM output and extract each actual mesh's ordered attempts."""
from pathlib import Path
import json
import numpy as np
HERE = Path(__file__).resolve().parent
ROOT = HERE / "raw"

def load(path):
    return json.loads(path.read_text())

def error(reference, candidate):
    return float(np.max(np.abs(candidate-reference))/np.max(np.abs(reference)))

def mesh_record(step):
    selection = step.get('backend_selection') or {}
    failed = step.get('failed_backends') or []
    override = step.get('backend_order_override') or {}
    retry = step.get('dense_retry') or {}
    return dict(degree=step.get('polynomial_degree'), panels=step.get('panels'), backend=step.get('backend'),
                attempts=[f['backend'] for f in failed]+[step.get('backend')], failures=[f['reason'] for f in failed],
                retry=retry.get('status'), override=override.get('source'), remaining=selection.get('retry_order'),
                seconds=step.get('seconds'), budget=selection.get('admission_budget_gib'))

def record(subject):
    case = load(subject/'case.json')
    cost = load(subject/'case.external.json')
    host = load(subject/'host.json')
    per_frequency = case.get('per_frequency') or [dict(ghz=case.get('frequency_ghz'), steps=case.get('full_steps',[]),
            certified=case.get('mesh_convergence_certified'), quality=case.get('quality_gate'), panel_count=case.get('panel_count'))]
    native = case.get('mapped_native_libraries')
    return dict(sha=host['product'], geometry=host['geometry'], grant_GiB=host['grant_GiB'], host=host['host'],
                cpus=host['cpus'], physical_total=host['physical_total'], wall_s=cost['seconds'],
                RSS_GiB=cost['peak_tree_bytes']/2**30, private_GiB=cost['peak_private_bytes']/2**30 if cost.get('peak_private_bytes') else None,
                outcome=case['outcome'], error=case.get('message'), fields_reference=load(subject/'summary.json').get('max_errors'),
                condition=case.get('condition_est_max'), residual=case.get('residual_norm_max'), native_mappings=native,
                frequencies=[dict(ghz=f['ghz'], panels=f['panel_count'], certified=f['certified'], quality=f['quality'], steps=[mesh_record(s) for s in f['steps']]) for f in per_frequency])

def compare(s_folder, c_folder, frequencies):
    comparisons=[]
    with np.load(s_folder/'case.npz') as stock, np.load(c_folder/'case.npz') as candidate:
        for k in ('TE','TM'):
            assert stock[k].shape==candidate[k].shape==(180*len(frequencies),)
        for i,f in enumerate(frequencies):
            channels={}
            for k in ('TE','TM'):
                a,b=stock[k][i*180:(i+1)*180],candidate[k][i*180:(i+1)*180]
                channels[k]=dict(relative=error(a,b), identical=bool(np.array_equal(a,b)))
            comparisons.append(dict(ghz=f['ghz'], **channels))
    return comparisons

def score():
    report={}
    for run in sorted(ROOT.glob('[0-9]*')):
        for item in sorted(run.glob('*')):
            if not item.is_dir(): continue
            subjects={s:record(item/s) for s in ('stock','candidate') if (item/s/'case.json').exists()}
            if not subjects: continue
            row=dict(run=run.name, subjects=subjects)
            if len(subjects)==2:
                s,c=subjects['stock'],subjects['candidate']
                assert s['sha'].startswith('414bb11') and c['sha'].startswith('e2fe358')
                row['time_saved_pct']=100*(1-c['wall_s']/s['wall_s'])
                if s['outcome']==c['outcome']=='published':
                    assert [tuple(f[k] for k in ('ghz','panels')) for f in s['frequencies']]==[tuple(f[k] for k in ('ghz','panels')) for f in c['frequencies']]
                    row['candidate_vs_stock']=compare(item/'stock',item/'candidate',c['frequencies'])
            report[item.name]=row
    return report

if __name__=='__main__':
    print(json.dumps(score(),indent=2))
