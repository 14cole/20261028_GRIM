"""Case lists of this review, from the 63-case coverage list of the earlier reviews (same geometries, frequencies and options)."""
import sys
r13, r = sys.argv[1:3]
src = [l.split() for l in open(r13 + '/s/r61b.txt') if l.split() and l.split()[0].endswith('__main')]
a, b, c = [], [], []
BOTH = ['GHOST_2D_DIRECT_FLUX:1', 'GHOST_HMATRIX_PROJECTION_CHECK:1']
AUD = ('c_base c_two egg_coat w_type4_pec_backed_coating rt_mag circ_mag w_type3_magnetic_dielectric_ppw60 rotated80 rt_g5e-6 rt_lossy rt_hi d_unequal d_three d_nested bridge60 w_type1_impedance_sheet '
       'w_type1_dielectric_bridge n5_cw_m25l bodies100mm w_type2_pec w_type2_ibc w_type5_two_dielectrics_ppw60 rt_n90_p2 rt_n90_p3').split()
for t in src:
    case = t[0][:-6]; geo = t[2].replace(r13, r); f, u = t[3], t[4]
    extra = [x for x in t[7:] if not x.startswith(('save=', 'ref=', 'fluxcount=', 'fluxsel=', 'fluxtile='))]
    env = [x[4:] for x in extra if x.startswith('env=')]; extra = [x for x in extra if not x.startswith('env=')]
    def line(tag, tree, method, more_env=()):
        e = ';'.join(list(env) + list(more_env))
        return ' '.join(['%s__%s' % (case, tag), '%s/t/%s/tools/GHOST' % (r, tree), geo, f, u, method, 'OUT', 'save=%s/out/cov/%s__%s.npz' % (r, case, tag), 'ref=%s/out/cov/%s__dense.npz' % (r, case)] + extra + (['env=' + e] if e else []))
    a.append(line('dense', 'main', 'dense'))
    for tag, tree, method, e in (('main', 'main', 'compressed', []), ('p65', 'p65', 'compressed', []), ('p66', 'p66', 'compressed', []), ('p66_dense', 'p66', 'dense', []), ('comb', 'comb', 'compressed', []),
                                 ('main_both', 'main', 'compressed', BOTH), ('comb_both', 'comb', 'compressed', BOTH), ('main_tiles', 'main', 'compressed', ['GHOST_HMATRIX_MIN_UNKNOWNS:0'] if False else None)):
        if e is None: continue
        b.append(line(tag, tree, method, e))
    if case in AUD:
        for tag, tree, e in (('main', 'main', []), ('p66', 'p66', []), ('comb', 'comb', []), ('comb_both', 'comb', BOTH)):
            ee = ';'.join(env + e)
            c.append(' '.join(['%s__%s' % (case, tag), '%s/t/%s/tools/GHOST' % (r, tree), geo, f, u, 'OUT'] + [x for x in extra if x.split('=')[0] in ('ppw', 'degree')] + (['env=' + ee] if ee else [])).rstrip())
open(r + '/s/lcova.txt', 'w').write('\n'.join(a) + '\n'); open(r + '/s/lcovb.txt', 'w').write('\n'.join(b) + '\n'); open(r + '/s/laud.txt', 'w').write('\n'.join(c) + '\n')
print(len(a), len(b), len(c), sorted(set(AUD) - set(t[0][:-6] for t in src)))
