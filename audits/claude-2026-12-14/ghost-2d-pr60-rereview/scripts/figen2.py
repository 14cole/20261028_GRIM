"""Generate the re-review fault-injection lists. usage: figen2.py R CAMPAIGN > list
 configurations: old = previous head 81b8aed with projection on; noff / non = new head 996f167 with projection off / on"""
import sys, itertools
R, camp = sys.argv[1:3]
roots = dict(old=f'{R}/t/old/tools/GHOST', noff=f'{R}/t/new/tools/GHOST', non=f'{R}/t/new/tools/GHOST')
envs = dict(old='env=GHOST_HMATRIX_PROJECTION_CHECK:1', noff='env=GHOST_HMATRIX_PROJECTION_CHECK:0', non='env=GHOST_HMATRIX_PROJECTION_CHECK:1')
cases = dict(rot=('rotated80', '1.46', '', 'rotated80'), sc=('sc380', '4.342857', '', 'sc380'), br=('bridge60', '1', '', 'bridge60'), rotw=('rotated80', '1.46', 'exp=weighted', 'rotated80'),
             brd=('bridge60', '1', 'pair=disk', 'bridge60'), brm=('bridge60', '1', 'pair=memory', 'bridge60'), rot2f=('rotated80', '1.46,1.5', '', 'rot2f'), rotbi=('rotated80', '1.46', 'step=30 bistatic=10 batch=4', 'rotbi'))
def line(case, cfg, stage, kind, mag, seed, extra='', method='compressed', suffix=''):
    g, f, x, ref = cases[case]; tag = f'{camp}_{case}_{cfg}_{stage}_{kind}_{mag}_{seed}{suffix}'
    return f'{tag} {roots[cfg]} {R}/geo/{g}.geo {f} meters {method} {R}/out/fi/{tag}.json ref={R}/out/fi/ref_{ref}.npz {envs[cfg]} {x} inj={stage},{kind},{mag},{seed} {extra}'.rstrip()
out = []
if camp == 'A':   # the original staged campaign
    for case, stage, kind, seed, cfg in itertools.product(('rot', 'sc'), ('recompress', 'blockrow', 'store', 'index', 'validate', 'postasm', 'postfactor'), ('entry', 'pair', 'row', 'rank1'), range(2), ('old', 'noff', 'non')):
        out.append(line(case, cfg, stage, kind, '1e-2', seed))
if camp == 'C':   # near/dense blocks, bit flips, nonfinite, scaling, other modes, disk pairing
    for cfg, seed in itertools.product(('old', 'noff', 'non'), range(2)):
        for stage in ('store', 'index', 'postasm', 'postfactor'):
            out.append(line('rot', cfg, stage, 'near', '1e-2', seed)); out.append(line('br', cfg, stage, 'near', '1e-2', seed)); out.append(line('br', cfg, stage, 'densefar', '1e-2', seed))
            for bit in ('20', '51', '62'): out.append(line('rot', cfg, stage, 'bitflip', bit, seed))
            out.append(line('rot', cfg, stage, 'nan', '1', seed)); out.append(line('rot', cfg, stage, 'scale', '1e-6', seed))
    for case, stage, kind, seed, cfg in itertools.product(('rotw', 'brd', 'brm'), ('blockrow', 'store', 'index', 'postasm', 'postfactor'), ('entry', 'near'), range(2), ('old', 'non')):
        out.append(line(case, cfg, stage, kind, '1e-2', seed))
        if case != 'rotw': out.append(line(case, cfg, stage, kind, '1e-2', seed, 'injpol=1', suffix='_tm'))
if camp == 'B':   # magnitude sweep at the stages the first review found open
    for stage, kind, mag, seed in itertools.product(('store', 'postfactor'), ('entry', 'rank1', 'near'), ('1e-9', '1e-7', '1e-5', '1e-3', '1e-1', '10'), range(2)):
        for cfg in ('old', 'noff'): out.append(line('rot', cfg, stage, kind, mag, seed))
if camp == 'D':   # boundaries between factorization, solve batches, residual and release
    ats = dict(beforesolve=(0, 1, 2), solvecall=(0, 1, 2), relerr=(0, 2), matmul=(0, 1, 3, 9, 30), release=(0, 2))
    for stage, kind, seed in itertools.product(ats, ('entry', 'rank1', 'near'), range(2)):
        for at in ats[stage]:
            for cfg in ('noff',) + (('old',) if stage in ('beforesolve', 'solvecall', 'matmul') and seed == 0 else ()):
                out.append(line('rot', cfg, stage, kind, '1e-2', seed, f'batch=24 injat={at}', suffix=f'_at{at}'))
    for stage, kind, at in itertools.product(('beforesolve', 'solvecall', 'matmul', 'relerr'), ('entry', 'near'), (0, 1, 4)):
        for cfg in ('noff', 'old'): out.append(line('rotbi', cfg, stage, kind, '1e-2', 0, f'injat={at}', suffix=f'_at{at}'))
        out.append(line('sc', 'noff', stage, kind, '1e-2', 0, f'batch=24 injat={at}', suffix=f'_at{at}'))
    for kind, at, pol in itertools.product(('entry', 'near'), (0, 3), (2, 3)):   # second frequency
        for stage in ('postasm', 'postfactor', 'solvecall'):
            out.append(line('rot2f', 'noff', stage, kind, '1e-2', 0, f'batch=24 injat={min(at,1)} injpol={pol}', suffix=f'_at{at}_p{pol}'))
    for stage, at, seed in itertools.product(('matmul',), (0, 2, 7), range(2)):   # during inverse construction
        out.append(line('rot', 'noff', stage, 'entry', '1e-2', seed, f'injat={at} injarm=start', suffix=f'_start{at}'))
if camp == 'E':   # structure: order, membership, columns, offsets, placement, product groups, permutation, sample values
    for kind, seed, cfg in itertools.product(('swap', 'drop', 'groupdrop', 'groupdup', 'columns', 'offsets', 'start', 'order', 'samplevalues'), range(3), ('noff', 'old')):
        out.append(line('rot', cfg, 'layout', kind, '1e-2', seed))
    for kind, seed in itertools.product(('groupdrop', 'groupdup', 'order', 'columns'), range(2)):
        out.append(line('sc', 'noff', 'layout', kind, '1e-2', seed)); out.append(line('br', 'noff', 'layout', kind, '1e-2', seed))
if camp == 'F':   # damage confined to the inverse
    for case, seed in itertools.product(('rot', 'sc', 'br'), range(2)):
        for kind, mag in (('entry', '1e-2'), ('entry', '1'), ('entry', '1e2'), ('entry', '1e4'), ('scale', '1e-3'), ('scale', '1'), ('zero', '0'), ('nan', '0'), ('noise', '1e-6'), ('noise', '1e-3'), ('noise', '1e-1')):
            for part in ('lu', 'e1', 'v12'):
                if case != 'rot' and (part != 'lu' or seed): continue
                out.append(line(case, 'noff', 'inverse', kind, mag, seed, f'invpart={part}', suffix=f'_{part}'))
if camp == 'G':   # Automatic: discard, replay with fresh tiles
    auto = 'profile=1 ram=0.62 keepmesh=1 athreads=1'
    for stage, kind, seed in itertools.product(('blockrow', 'store', 'index', 'postasm', 'postfactor', 'beforesolve', 'solvecall', 'relerr', 'matmul'), ('entry', 'near'), range(2)):
        if stage == 'blockrow' and kind == 'near': continue
        out.append(line('rot', 'noff', stage, kind, '1e-2', seed, auto + ' batch=24 injat=1', method='auto'))
    for stage, kind in itertools.product(('store', 'postfactor', 'solvecall'), ('entry', 'near')):
        out.append(line('rot', 'old', stage, kind, '1e-2', 0, auto + ' batch=24 injat=1', method='auto'))
        out.append(line('rot2f', 'noff', stage, kind, '1e-2', 0, auto + ' batch=24 injat=1 injpol=2', method='auto', suffix='_f2'))
        out.append(line('sc', 'noff', stage, kind, '1e-2', 0, 'profile=1 ram=0.3 keepmesh=1 athreads=1 batch=24 injat=1', method='auto'))
        for pair in ('memory', 'disk'):
            for pol in (0, 1):
                out.append(line('br', 'noff', stage, kind, '1e-2', 0, f'profile=1 ram=0.9 keepmesh=1 athreads=1 pair={pair} injpol={pol} batch=24 injat=1', method='auto', suffix=f'_{pair}{pol}'))
    for tf in ('integrity', 'memerr', 'reject', 'interrupt'):   # second failure during the replay
        out.append(line('rot', 'noff', 'postfactor', 'entry', '1e-2', 0, auto + f' tilefault={tf}', method='auto', suffix=f'_tile{tf}'))
    for ram in ('0.25', '0.3', '0.4'):   # tile admission at small budgets
        out.append(line('rot', 'noff', 'postfactor', 'entry', '1e-2', 0, f'profile=1 ram={ram} keepmesh=1 athreads=1', method='auto', suffix=f'_ram{ram}'))
    for stage in ('postfactor', 'solvecall', 'store'):   # explicit compressed must stop
        out.append(line('rot', 'noff', stage, 'entry', '1e-2', 0, 'batch=24 injat=1', suffix='_explicit'))
print('\n'.join(out))
