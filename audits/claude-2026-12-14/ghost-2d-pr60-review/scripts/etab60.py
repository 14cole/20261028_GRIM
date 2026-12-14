"""Recovery, backward-error, spike and Codex-command tables. usage: etab60.py OUT TABLES"""
import sys, json, glob, os
O, T = sys.argv[1:3]
with open(T + '/recovery.txt', 'w') as h:
    h.write('run | outcome | backend | selected | rejections | operators (None = tiled) | projection faults raised | injection applied | inverse upgrade reason | scratch left | warnings\n')
    for f in sorted(glob.glob(O + '/e/*.json')):
        d = json.load(open(f)); fe = d.get('field_error') or {}; sel = d.get('selection') or {}
        h.write(' | '.join(str(x) for x in (os.path.basename(f)[:-5], 'ERROR ' + d['error'][:100] if d.get('error') else 'field error vs dense %.1e' % max(fe.values()), d.get('backend'), sel.get('selected'), [r[:40] for r in (d.get('rejections') or [])][:3], d.get('operators'),
                (d.get('projfault') or {}).get('raised'), (d.get('inj') or {}).get('applied'), [(u or {}).get('reason', '')[:60] for u in (d.get('upgrade') or [])], d.get('left_in_tmpdir'), [w[:70] for w in (d.get('warnings') or [])][:2])) + '\n')
with open(T + '/backward_error.txt', 'w') as h:
    h.write('run | unknowns | field vs dense | physical | equilibrated | operator worst relative row error | rows above 1e-11 (TE, TM) | condition | seconds\n')
    for f in sorted(glob.glob(O + '/eq/*.json'), key=lambda f: (os.path.basename(f).split('_', 1)[1], f)):
        d = json.load(open(f))
        if d.get('error'): h.write(os.path.basename(f) + ' ERROR ' + d['error'][:90] + '\n'); continue
        ops = [c['operator'] for c in d['checks'] if 'operator' in c]
        h.write(' | '.join(str(x) for x in (os.path.basename(f)[:-5], d['dofs'], '%.1e' % max(d['field_error'].values()), '%.1e' % d['max_codex_physical'], '%.1e' % d['max_codex_equilibrated'], '%.1e' % d.get('operator_worst_relative_row_error', 0), [o['rows_above_1e_11'] for o in ops], '%.1e' % d['dense_condition'], '%.0f' % d['seconds'])) + '\n')
    h.write('\nstandard-mode regression cases with equilibrated all-row error above 1e-12 (projection on; identical on main)\ncase | equilibrated | physical | product backward error (retained operator) | product exact-sample-row error | componentwise\n')
    for f in sorted(glob.glob(O + '/reg/*_on.json')):
        d = json.load(open(f))
        if d.get('error') or (d.get('max_codex_equilibrated') or 0) < 1e-12: continue
        h.write(' | '.join(str(x) for x in (os.path.basename(f)[:-8], '%.2e' % d['max_codex_equilibrated'], '%.2e' % d['max_codex_physical'], ['%.1e' % v for v in d.get('max_backward_error')], '%.1e' % d.get('sampled_backward_error'), '%.1e' % d['max_componentwise'])) + '\n')
with open(T + '/input_spike.txt', 'w') as h:
    h.write('run | fit read the coefficient (hits) | rejections | field error vs dense (reference without the spike)\n')
    for f in sorted(glob.glob(O + '/fi/S_*.json')):
        d = json.load(open(f)); sp = d.get('spike') or {}; fe = d.get('field_error') or {}
        h.write(' | '.join(str(x) for x in (os.path.basename(f)[:-5], sp.get('hits'), [r[:40] for r in d.get('rejections')], '%.1e' % max(fe.values()) if fe else d.get('error', '')[:60])) + '\n')
with open(T + '/codex_commands.txt', 'w') as h:
    h.write("Codex's benchmark script, audit mode: case | config | unknowns | worst relative peak field error | physical | equilibrated | inverse max rank\n")
    for t in ('foil2', 'kite3', 'rotated80w', 'sheet40d', 'trap_p3', 'trap2_p3'):
        for c in ('main', 'off', 'on'):
            try: d = json.load(open(f'{O}/codex/{t}_{c}.json'))
            except Exception: continue
            h.write(' | '.join(str(x) for x in (t, c, d['dofs'], '%.3e' % max(d['relative_peak_error'].values()), '%.2e' % max(x['physical'] for x in d['checks']), '%.2e' % max(x['equilibrated'] for x in d['checks']), d.get('inverse_max_rank'))) + '\n')
with open(T + '/coating.txt', 'w') as h:
    h.write('distorted TYPE 4 coatings, P3, 20 panels per wavelength: run | unknowns | field vs dense | physical | equilibrated | error\n')
    for f in sorted(glob.glob(O + '/coat/*.json')):
        d = json.load(open(f)); fe = d.get('field_error') or {}
        h.write(' | '.join(str(x) for x in (os.path.basename(f)[:-5], d.get('dofs'), '%.1e' % max(fe.values()) if fe else None, d.get('max_codex_physical'), d.get('max_codex_equilibrated'), (d.get('error') or '')[:80])) + '\n')
