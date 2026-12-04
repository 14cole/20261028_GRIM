"""Recompute each application's live-memory outcome and stage alignment."""
import csv
import gzip
import json
import sys
from pathlib import Path

results = Path(sys.argv[1])
gib=2**30
both={}
for name in ('stock','product'):
    folder=results/name
    events=[json.loads(line) for line in (folder/'case.events.jsonl').read_text().splitlines()]
    job=json.loads((folder/'case.json').read_text())
    assert job.get('error')=='OriginalCubicSpoolObserved', (job.get('error'),job.get('message'))
    gate=next(e for e in events if e['event']=='selected_gate')
    enter=next(e for e in events if e['event']=='spool_enter' and e['target'])
    starts=[e for e in events if e['event']=='start']
    start=next(e for e in starts if e['family']==8 and e['degree']==3 and e['mode']=='dense')
    initial=json.loads((folder/'forecast.json').read_text())
    assert set([initial['request']['selected']]+initial['request']['retry_order']) == {'compressed','dense'}
    with gzip.open(folder/'case.rss.csv.gz','rt') as f:
        samples=[(int(r['t']),int(r['tree'])) for r in csv.DictReader(f)]
    original=[(t,r) for t,r in samples if start['t']<=t<=enter['t']]
    peak_t, peak=max(original,key=lambda sample:sample[1])
    crossings=[(t,r) for t,r in original if r>4.95*gib]
    both[name]=dict(grant_gib=4.95,request_order=[initial['request']['selected']]+initial['request']['retry_order'],
        live_spool_gate_outcome=gate['outcome'],live_spool_gate_error=gate.get('error'),live_spool_gate_message=gate.get('message'),
        system_dofs=enter['plan']['system_dofs'], peak_forecast_gib=enter['plan']['peak_bytes']/gib,
        external_P3_peak_before_gate_gib=peak/gib, root_hwm_at_gate_gib=enter['hwm']/gib,
        absolute_RSS_at_gate_gib=enter['rss']/gib,root_hwm_at_P3_start_gib=start['hwm']/gib,
        absolute_RSS_at_P3_start_gib=start['rss']/gib,external_before_gate_over_grant=bool(crossings),
        elapsed_P3_start_to_gate_s=(enter['t']-start['t'])*1e-9,
        first_cross_seconds_before_gate=(enter['t']-crossings[0][0])*1e-9 if crossings else None,
        peak_seconds_before_gate=(enter['t']-peak_t)*1e-9,
        mesh_signatures=[(e['panels'],e['nodes'],e['sha256']) for e in events if e['event']=='mesh'],
        prior_attempts=[(e['degree'],e['family'],e['mode'],e['pol']) for e in starts],
        new_retry_calls=sum(e['event']=='new_reprice' for e in events),
        external=json.loads((folder/'case.external.json').read_text()))
print(json.dumps(both,indent=2))
(results/'paired.json').write_text(json.dumps(both,indent=2))
