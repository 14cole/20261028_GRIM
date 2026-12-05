"""Compare stored complete complex fields, admissions, and source of refusals."""
from pathlib import Path
import json
import numpy as np

groups = ['serial','concurrent','pressure','stock-pressure']
results={}
for mode in groups:
    folder=Path(mode)
    data=json.loads((folder/'run.json').read_text())
    report={}
    for name,case in data['results'].items():
        assert case['outcome']=='published' and case['certified'] and case['quality']
        metric={}
        with np.load(folder/(name+'.npz'),allow_pickle=False) as got, np.load(Path('serial')/(name+'.npz'),allow_pickle=False) as control:
            for key in ['TE','TM']:
                assert got[key].shape==control[key].shape==(180,)
                assert np.isfinite(got[key]).all()
                metric[key]={'bit_identical':got[key].tobytes()==control[key].tobytes(),
                             'peak_normalized_difference':float(np.max(np.abs(got[key]-control[key]))/np.max(np.abs(control[key])))}
        traced=[e for e in data['events'] if e['name']==name]
        matrices=[{'unknowns':e['n'],'MiB':round(e['rss']/2**20,3),'storage':e['storage'],
                   'live_ledger_count':len(e['live']), 'shared_process':e['shared'],'repriced':e['repriced'],
                   'actually_admitted': [c['admitted'] for c in e['checks']],
                   'request_charge_after_gib':[c['reserved_usage_after_allocation_gib'] for c in e['checks']]}
                  for e in traced if e['event']=='matrix']
        spool=[{'unknowns':e['n'],'status':e['event'],'reason':e.get('reason')} for e in traced if e['event'] in ('factor_spool_refused','factor_spool_passed')]
        report[name]=dict(metrics=metric,grant_gib=case['grant'],final_panels=case['panels'],backend_sequence=case['steps'],
                          rejections=case['rejections'],raw_process_prechecks=sum(e['event']=='raw_preallocation_check' for e in traced),
                          matrices=matrices,spool=spool)
    results[mode]=report
Path("scored.json").write_text(json.dumps(results,indent=2))
