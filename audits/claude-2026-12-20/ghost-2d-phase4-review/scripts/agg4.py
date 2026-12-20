"""Aggregate of cmp_*.json: the 13 P3 coating meshes per arm, and the remaining cases one line each."""
import json, sys, numpy as np
rows = [r for f in sys.argv[1:] for r in json.load(open(f))]
coat = [r for r in rows if r['case'].startswith('hN') and not r['case'].endswith('r') and r['arm'] in 'SWDB' and len(r['arm']) == 1]
print('P3 coating family (13 meshes, 722 columns each)')
for a in 'SWDB':
    q = [r for r in coat if r['arm'] == a]
    if not q: continue
    w = {r['case']: r for r in coat if r['arm'] == 'W'}
    print(a, 'meshes', len(q), 'columns', sum(r['columns'] for r in q), 'meshes with no miss', sum(r['any_miss'] == 0 for r in q), '| residual miss', sum(r['residual_miss'] for r in q), 'field miss', sum(r['field_miss'] for r in q), 'either', sum(r['any_miss'] for r in q),
          '| worst phys %.2e eq %.2e field %.2e dB %.1e phase %.1e deg' % (max(r['max_physical'] for r in q), max(r['max_equilibrated'] for r in q), max(r['max_field'] for r in q), max(r['max_db'] for r in q), max(r['max_phase_deg'] for r in q)),
          '| median coef vs W %.3f retained vs W %.3f' % (np.median([r['coefficients']/w[r['case']]['coefficients'] for r in q]), np.median([r['retained']/w[r['case']]['retained'] for r in q])), 'gate fail', sum(not r['gate'] for r in q))
print('\nother cases: case arm cols | residual field either | worst eq, field | dB, phase')
for r in rows:
    if r in coat or r['arm'] == 'dense LU' or (r['case'].startswith('hN') and not r['case'].endswith('r')): continue
    print(f"{r['case']:8s} {r['arm']:10s} {r['dofs']:5d} {r['columns']:4d} | {r['residual_miss']:4d} {r['field_miss']:4d} {r['any_miss']:4d} | {r['max_equilibrated']:.2e} {r['max_field']:.2e} [{r['max_field_by_channel'][0]:.1e} {r['max_field_by_channel'][1]:.1e}] | {r['max_db']:.1e} {r['max_phase_deg']:.1e} null {r['null_db']:.0f} dB | coef {r['coefficients']} ret {r['retained']/2**20:.1f} rank {r['max_rank']} {r.get('kit_digest_equal','')}")
