"""Build the case lists of this review from the 63-case coverage list of the previous review (same geometries, frequencies and options)."""
import sys
r13, r14 = sys.argv[1:3]
src = [l.split() for l in open(r13 + '/s/r61b.txt') if l.split() and l.split()[0].endswith('__main')]
a, b, c = [], [], []
AUD = ('c_base c_two c_lossy c_mag c_hi c_gap c_rot egg_coat w_type4_pec_backed_coating rt_mag circ_mag w_type3_magnetic_dielectric_ppw60 rotated80 rt_g5e-6 rt_lossy '
       'rt_hi d_unequal bridge60 w_type1_impedance_sheet w_type1_dielectric_bridge n5_cw_m25l bodies100mm').split()
for t in src:
    case = t[0][:-6]; geo = t[2].replace(r13, r14); f, u = t[3], t[4]
    extra = [x for x in t[7:] if not x.startswith(('save=', 'ref=', 'fluxcount=', 'fluxsel=', 'fluxtile='))]
    env = [x[4:] for x in extra if x.startswith('env=')]; extra = [x for x in extra if not x.startswith('env=')]
    def line(tag, tree, method, out, more_env=(), more=()):
        e = ';'.join(list(env) + list(more_env))
        return ' '.join(['%s__%s' % (case, tag), '%s/t/%s/tools/GHOST' % (r14, tree), geo, f, u, method, 'OUT', 'save=%s/out/%s/%s__%s.npz' % (r14, out, case, tag),
                         'ref=%s/out/r61/%s__dense_off.npz' % (r14, case)] + extra + list(more) + (['env=' + e] if e else []))
    a.append(line('dense_off', 'p61', 'dense', 'r61', ['GHOST_2D_DIRECT_FLUX:0'], ['fluxcount=1']))
    for tag, tree, method, e, more in (('dense_on', 'p61', 'dense', ['GHOST_2D_DIRECT_FLUX:1'], ['fluxcount=1']), ('main', 'main', 'compressed', [], []),
                                       ('off', 'p61', 'compressed', ['GHOST_2D_DIRECT_FLUX:0'], ['fluxcount=1']), ('on', 'p61', 'compressed', ['GHOST_2D_DIRECT_FLUX:1'], ['fluxcount=1']),
                                       ('seloff', 'p61', 'compressed', ['GHOST_2D_DIRECT_FLUX:1'], ['fluxcount=1', 'fluxsel=off']),
                                       ('main_dense', 'main', 'dense', [], [])):
        b.append(line(tag, tree, method, 'r61', e, more))
    for tag, tree, method, e in (('p63', 'p63', 'compressed', []), ('p63_dense', 'p63', 'dense', []), ('comb_off', 'comb', 'compressed', []),
                                 ('comb_both', 'comb', 'compressed', ['GHOST_2D_DIRECT_FLUX:1', 'GHOST_HMATRIX_PROJECTION_CHECK:1']),
                                 ('comb_dense_on', 'comb', 'dense', ['GHOST_2D_DIRECT_FLUX:1'])):
        b.append(line(tag, tree, method, 'r61', e, []))
    if case in AUD:
        for tag, tree, e in (('main', 'main', []), ('p63', 'p63', []), ('comb_off', 'comb', []), ('comb_both', 'comb', ['GHOST_2D_DIRECT_FLUX:1', 'GHOST_HMATRIX_PROJECTION_CHECK:1'])):
            ee = ';'.join(env + e)
            c.append(' '.join(['%s__%s' % (case, tag), '%s/t/%s/tools/GHOST' % (r14, tree), geo, f, u, 'OUT'] + [x for x in extra if x.split('=')[0] in ('ppw', 'degree')] + (['env=' + ee] if ee else [])))
open(r14 + '/s/l61a.txt', 'w').write('\n'.join(a) + '\n'); open(r14 + '/s/l61b.txt', 'w').write('\n'.join(b) + '\n'); open(r14 + '/s/laud.txt', 'w').write('\n'.join(c) + '\n')
print(len(a), len(b), len(c), sorted(set(AUD) - set(t[0][:-6] for t in src)))
