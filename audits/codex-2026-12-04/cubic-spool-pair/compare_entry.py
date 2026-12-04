"""For the first original P3 Dense attempt, compare process RSS gain with one full matrix."""
from pathlib import Path
import csv
import gzip
import json
import sys

def inspect(root):
    events = [json.loads(record) for record in (root/'case.events.jsonl').read_text().splitlines()]
    s = next(e for e in events if e['event']=='start' and e['family']==8 and e['degree']==3 and e['mode']=='dense')
    g = next(e for e in events if e['event']=='spool_enter' and e['t']>s['t'])
    with gzip.open(root/'case.rss.csv.gz','rt') as src:
        samples = [(int(r['t']),int(r['tree'])) for r in csv.DictReader(src)]
    within = [(t,b) for t,b in samples if s['t'] <= t <= g['t']]
    qs = next((e for e in events if e['event']=='selected_gate'),None)
    if qs is None:
        next_signal = next(e for e in events if e['event'] in ('spool_leave','spool_refusal') and e['t']>g['t'])
        verdict = 'refused' if next_signal['event']=='spool_refusal' else 'passed'
    else:
        verdict = qs['outcome']
    G=2**30
    d=g['plan']['system_dofs']
    one=16*d*d /G
    above=[(t,b) for t,b in within if b/G>4.95]
    return dict(system_dofs=d, single_complex128_matrix_gib=one,
                entry_rss_gib=s['rss']/G, entry_plus_one_matrix_gib=s['rss']/G+one,
                rss_at_spool_gib=g['rss']/G, actual_delta_gib=(g['rss']-s['rss'])/G,
                peak_tree_before_first_original_spool_gib=max(b for t,b in within)/G,
                crossed_before_spool=bool(above),first_cross_seconds_before_spool=(g['t']-above[0][0])/1e9 if above else None,
                gap_between_actual_spool_and_entry_plus_one_matrix_gib=(g['rss']-s['rss'])/G-one,
                gate=verdict)
if __name__=='__main__':
    print(json.dumps({name:inspect(Path(path)) for name,path in zip(sys.argv[1::2],sys.argv[2::2])},indent=2))
