# Compare my Linux all-row census of the 8 GHz airfoil operator on main (from the G2D-0036 review) with the Windows violation table.
import sys, csv, numpy as np
cen, ev = sys.argv[1], sys.argv[2]
V = list(csv.DictReader(open(ev + '/G2D-0019-v001-operator-violations.csv')))
for tag in ('W8', 'P8'):
    for name, pol in (('TM', None), ('TE', None)):
        try: z = np.load(f'{cen}/{tag}-{name}.npz')
        except Exception as e: print(tag, name, 'unavailable'); continue
        phys = (z['tot_p'] + z['tail'])/float(z['operator_norm']); scal = (z['tot_s'] + z['tail']*z['cc'].max())*z['cr']/float(z['compression_norm'])
        if not scal.any(): print(tag, name, 'empty'); continue
        order = z['order']; over = np.flatnonzero(scal > 1e-11); dof = set(int(order[i]) for i in over); k = int(scal.argmax())
        ls, le = z['leaf_start'], z['leaf_stop']; leaves = {int(np.searchsorted(ls, i, 'right') - 1) for i in over}
        line = f'{tag} {name}: rows covered {int((z["norm"] > 0).sum())}; scaled over 1e-11: {len(over)}; physical over: {int((phys > 1e-11).sum())}; peak scaled {scal.max():.5e} at DOF {int(order[k])}; leaves {[(l, int(ls[l]), int(le[l])) for l in sorted(leaves)]}'
        for p in ('VV', 'HH'):
            w = {int(r['original']): float(r['scaled']) for r in V if r['arm'] == 'C' and r['pol'] == p and r['scaled_over'] == 'True'}
            if w:
                inv = {int(order[i]): float(scal[i]) for i in over}
                same = set(w) == dof
                line += f' | vs Windows {p}: same DOF set {same}'
                if same: line += f', max relative difference of scaled error {max(abs(inv[d]-w[d])/w[d] for d in w):.2e}'
        print(line)
print('\nrow-level comparison, damaged leaf only (my census covers leaf 69 and its sibling, 356 rows)')
for name, p in (('TE', 'VV'), ('TM', 'HH')):
    z = np.load(f'{cen}/W8-{name}.npz'); scal = (z['tot_s'] + z['tail']*z['cc'].max())*z['cr']/float(z['compression_norm']); order = z['order']
    mine = {int(order[i]): float(scal[i]) for i in np.flatnonzero(scal > 0)}
    w = {int(r['original']): float(r['scaled']) for r in V if r['arm'] == 'C' and r['pol'] == p}
    wo = {d for d, v in w.items() if v > 1e-11}; mo = {d for d, v in mine.items() if v > 1e-11}
    print(f'{p}: Windows over {len(wo)}, Linux over {len(mo)}, common {len(wo & mo)}, Windows only {sorted(wo - mo)} (my values {[f"{mine.get(d, 0):.3e}" for d in sorted(wo - mo)]}), Linux only {sorted(mo - wo)}')
    r = [mine[d]/w[d] for d in wo & mo]; print(f'    ratio Linux/Windows of scaled error on common rows: min {min(r):.4f} median {np.median(r):.4f} max {max(r):.4f}')
    print(f'    row 10051: Windows {w.get(10051, float("nan")):.6e} Linux {mine.get(10051, float("nan")):.6e}')
