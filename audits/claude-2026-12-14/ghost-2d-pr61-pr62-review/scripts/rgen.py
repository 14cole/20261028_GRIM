"""Regression / coverage list for PR #61. usage: rgen.py R > r61.txt
Per case: dense with the flag off (reference) and on, compressed on main, on PR #61 with the flag off, on, and the two
isolating variants (selection off = re-tiling only, tile kept = direct formula only)."""
import sys
R = sys.argv[1]; O = R + '/out/r61'; G = {k: f'{R}/t/{k}/tools/GHOST' for k in ('main', 'p61', 'comb')}
cases = []
for g in 'rotated80 rt_core rt_hi rt_lossy rt_mag rt_g5e-6 rt_g3e-4 rt_g2e-5 rt_g2e-3 rt_g2e-2 rt_100 rt_lossless rt_same rt_t0.03 rt_t0.1'.split(): cases.append((g, g, '1.46', ''))
for g in 'bodies600 bodies100mm d_three d_unequal d_nested n5_cw_m9 n5_cw_m25 n5_cw_m25l n5_cw_m100 n5_cw_air n3_ccw_m9 n3_ccw_void circ_mag n_none'.split(): cases.append((g, g, '1', ''))
for g in 'w_type3_bulk_dielectric w_type3_magnetic_dielectric w_type5_two_dielectrics w_d_nested'.split():
    cases.append((g + '_ppw160', 'new/' + g, '10', 'ppw=160')); cases.append((g + '_ppw60', 'new/' + g, '10', 'ppw=60'))
for g, f, o in (('c_two', '1', ''), ('c_base', '1', ''), ('egg_coat', '1', ''), ('bridge60', '1', ''), ('new/w_type2_pec', '10', 'ppw=200'), ('new/w_type2_ibc', '10', 'ppw=200'),
                ('new/w_type4_pec_backed_coating', '10', 'ppw=60'), ('new/w_type1_impedance_sheet', '10', 'ppw=60'), ('new/w_type1_dielectric_bridge', '10', 'ppw=60')):
    cases.append((g.split('/')[-1], g, f, o))
cases += [('rt_n90_p2', 'rt_n90', '1.46', 'degree=2'), ('rt_n90_p3', 'rt_n90', '1.46', 'degree=3'), ('rt_n90_p1', 'rt_n90', '1.46', ''), ('bodies600_p2_2ghz', 'bodies600', '2', 'degree=2')]
for f in ('0.3', '0.73', '2.9', '5'): cases.append((f'rotated80_f{f}', 'rotated80', f, ''))
cases += [('rotated80_t4', 'rotated80', '1.46', 'threads=4'), ('d_three_t4', 'd_three', '1', 'threads=4'), ('rotated80_bi', 'rotated80', '1.46', 'bistatic=10 step=30'), ('d_nested_bi', 'd_nested', '1', 'bistatic=10 step=30'),
          ('rotated80_2f', 'rotated80', '1.3,1.46', ''), ('rotated80_w', 'rotated80', '1.46', 'env2=GHOST_HMATRIX_EXPERIMENT:weighted'), ('d_three_both', 'd_three', '1', 'env2=GHOST_HMATRIX_EXPERIMENT:both'),
          ('rotated80_proj', 'rotated80', '1.46', 'env2=GHOST_HMATRIX_PROJECTION_CHECK:1'), ('rotated80_tiles', 'rotated80', '1.46', 'env2=GHOST_HMATRIX_MIN_UNKNOWNS:0')]
for tag, g, f, opt in cases:
    env2 = ''
    if 'env2=' in opt: env2 = ';' + opt.split('env2=')[1]; opt = opt.split('env2=')[0]
    base = f"{R}/geo/{g}.geo {f} meters"
    def line(name, rev, method, flag, extra=''):
        print(f"{tag}__{name} {G[rev]} {base} {method} OUT save={O}/{tag}__{name}.npz ref={O}/{tag}__dense_off.npz fluxcount=1 env=GHOST_2D_DIRECT_FLUX:{flag}{env2} {opt} {extra}".replace('  ', ' ').strip())
    line('dense_off', 'p61', 'dense', 0); line('dense_on', 'p61', 'dense', 1)
    print(f"{tag}__main {G['main']} {base} compressed OUT save={O}/{tag}__main.npz ref={O}/{tag}__dense_off.npz {('env=' + env2[1:]) if env2 else ''} {opt}".replace('  ', ' ').strip())
    line('off', 'p61', 'compressed', 0); line('on', 'p61', 'compressed', 1); line('seloff', 'p61', 'compressed', 1, 'fluxsel=off'); line('keep', 'p61', 'compressed', 1, 'fluxtile=keep')
    line('dense_keep', 'p61', 'dense', 1, 'fluxtile=keep')
