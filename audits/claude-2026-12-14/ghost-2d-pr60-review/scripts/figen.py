"""Generate fault-injection command lists. usage: figen.py R CAMPAIGN > list"""
import sys, itertools
R, camp = sys.argv[1:3]
roots = dict(main=f'{R}/t/main/tools/GHOST', off=f'{R}/t/p60/tools/GHOST', on=f'{R}/t/p60/tools/GHOST')
envs = dict(main='', off='env=GHOST_HMATRIX_PROJECTION_CHECK:0', on='env=GHOST_HMATRIX_PROJECTION_CHECK:1')
cases = dict(rot=('rotated80', '1.46', ''), sc=('sc380', '4.342857', ''), br=('bridge60', '1', ''), rotw=('rotated80', '1.46', 'exp=weighted'), brd=('bridge60', '1', 'pair=disk'))
def line(case, cfg, stage, kind, mag, seed, extra=''):
    g, f, x = cases[case]; tag = f'{camp}_{case}_{cfg}_{stage}_{kind}_{mag}_{seed}'
    return f'{tag} {roots[cfg]} {R}/geo/{g}.geo {f} meters compressed {R}/out/fi/{tag}.json ref={R}/out/fi/ref_{g}.npz {envs[cfg]} {x} inj={stage},{kind},{mag},{seed} {extra}'
out = []
if camp == 'A':   # stage coverage
    for case, stage, kind, seed, cfg in itertools.product(('rot', 'sc'), ('recompress', 'blockrow', 'store', 'index', 'validate', 'postasm', 'postfactor'), ('entry', 'pair', 'row', 'rank1'), range(4), ('main', 'off', 'on')):
        out.append(line(case, cfg, stage, kind, '1e-2', seed))
if camp == 'B':   # magnitude sweep
    for stage, kind, mag, seed in itertools.product(('blockrow', 'store'), ('entry', 'rank1', 'pair'), ('1e-9', '1e-7', '1e-6', '1e-5', '1e-4', '1e-3', '1e-1', '10'), range(5)):
        for cfg in (('on', 'off') if stage == 'blockrow' else ('on',)):
            out.append(line('rot', cfg, stage, kind, mag, seed))
if camp == 'C':   # uncovered storage, bit flips, nonfinite, scaling, other modes
    for cfg, seed in itertools.product(('main', 'on'), range(4)):
        for stage in ('index', 'postasm'):
            out.append(line('rot', cfg, stage, 'near', '1e-2', seed)); out.append(line('br', cfg, stage, 'near', '1e-2', seed))
        for bit in ('20', '40', '51', '55', '62'):
            for stage in ('blockrow', 'store', 'index'): out.append(line('rot', cfg, stage, 'bitflip', bit, seed))
        for stage in ('blockrow', 'store', 'index', 'postasm'):
            out.append(line('rot', cfg, stage, 'nan', '1', seed)); out.append(line('rot', cfg, stage, 'scale', '1e-6', seed))
    for case, stage, kind, seed, cfg in itertools.product(('rotw', 'br', 'brd'), ('blockrow', 'store', 'index', 'postasm'), ('entry', 'rank1'), range(3), ('main', 'on')):
        out.append(line(case, cfg, stage, kind, '1e-2', seed))
    for case, stage, seed, cfg in itertools.product(('brd',), ('blockrow', 'store', 'index', 'postasm'), range(3), ('main', 'on')):
        out.append(line(case, cfg, stage, 'entry', '1e-2', seed, 'injpol=1').replace(f'_{seed}.json', f'_{seed}_tm.json').replace(f'_{seed} ', f'_{seed}_tm ', 1))
print('\n'.join(out))
