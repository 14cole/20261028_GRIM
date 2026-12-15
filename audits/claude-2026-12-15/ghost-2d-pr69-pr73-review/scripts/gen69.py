"""Run lists for the PR #69 review. usage: gen69.py SCRATCH EGG_GEO"""
import sys
R, EGG = sys.argv[1:3]; T = R + '/t/p69/tools/GHOST'
RES = dict(n0='19.90317267,-8.055637001,1,0', n1='26.94255526,-9.758631043,1,0', low='82.66219848,-19.27751038,1,0')
def line(d, tag, v, **kw):
    return '%s__%s %s OUT variant=%s save=%s/out/%s/%s__%s.npz %s\n' % (tag, v, T, v, R, d, tag, v, ' '.join('%s=%s' % i for i in kw.items()))
with open('l69r.txt', 'w') as f:      # resonance scans against the analytic series, 1024-gon and the PR test's 192-gon
    for name, mat in RES.items():
        for fr in ('0.980', '0.990', '0.996', '0.998', '1.000', '1.002', '1.004', '1.010', '1.020'):
            for v in ('standard', 'core', 'flip_core', 'absorbing'): f.write(line('r', '%s_f%s' % (name, fr), v, n=1024, mat=mat, f=fr, step=90))
        for v in ('standard', 'core'): f.write(line('r', '%s192_f1.000' % name, v, n=192, mat=mat, f='1.000', step=90))
with open('l69h.txt', 'w') as f:      # same 256-gon at P1, P2, P3 on each resonance
    for name, mat in RES.items():
        for d in (1, 2, 3):
            for v in ('standard', 'core', 'flip_both'): f.write(line('h', '%s_p%d' % (name, d), v, shape='cyl', orient='cw', n=256, mat=mat, f='1.000', degree=d, step=15))
MAT = dict(lossless='4,0,1,0', vweak='4,-0.03,1,0', weak='4,-0.3,1,0', mid='4,-1.31,1,0', strong='9,-1.5,2.5,-1.2')
SHAPE = dict(cw='shape=cyl orient=cw n=256 f=1', ecc='shape=ecc dx=0.03 dy=0.01 n=256 f=1', close='shape=ecc dx=0.0415 n=256 f=1', star='shape=star a=0.09 n=256 f=1',
             square='shape=square a=0.09 b=0.13 n=256 f=1', thinsq='shape=square a=0.125 b=0.13 n=256 f=1', ecc3='shape=ecc dx=0.03 dy=0.01 n=512 f=3', star3='shape=star a=0.09 n=512 f=3')
with open('l69c.txt', 'w') as f:      # shape/material controls: P1 variants against same-polygon P3 references in two formulations
    for sh, geo in SHAPE.items():
        for m, mat in MAT.items():
            if sh in ('ecc3', 'star3') and m in ('lossless', 'vweak', 'mid'): continue
            for d, vs in ((1, ('standard', 'core', 'flip_core', 'flip_both')), (3, ('standard', 'flip_both', 'core'))):
                for v in vs:
                    f.write('%s_%s_p%d__%s %s OUT variant=%s %s mat=%s degree=%d step=15 save=%s/out/c/%s_%s_p%d__%s.npz\n' % (sh, m, d, v, T, v, geo, mat, d, R, sh, m, d, v))
EGGM = dict(egg='9,-1.5,2.5,-1.2', mid='9,-1.5,2.5,0', weak='9,-0.3,2.5,0', lossless='9,0,2.5,0', strong='9,-6,2.5,-2')
with open('l69e.txt', 'w') as f:      # egg: P1 variants, then the 6-8 GiB dense P2 runs (run this list one at a time)
    for d, vs in ((1, ('standard', 'core', 'flip_core', 'flip_both', 'absorbing')), (2, ('core', 'standard', 'flip_both'))):
        for m, mat in EGGM.items():
            for v in vs:
                f.write('egg_%s_p%d__%s %s OUT variant=%s shape=egg file=%s mat=%s f=1 degree=%d threads=2 save=%s/out/e/egg_%s_p%d__%s.npz\n' % (m, d, v, T, v, EGG, mat, d, R, m, d, v))
