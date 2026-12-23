"""Print the seeded fault jobs for one case, one group per line block. jobs.py CASE GROUP"""
import sys
case, group = sys.argv[1:]
J = []
def job(arm, **env): J.append(' '.join('%s=%s' % kv for kv in env.items())+' -- %s fmm %s' % (case, arm))
mags = ['1e-12', '1e-11', '1e-10', '1e-9', '1e-8', '1e-7', '1e-6', '1e-5', '1e-4', '1e-3', '1e-2', '1e-1']
if group == 'unsampled':
    for m in mags:
        for s in (1, 2, 3, 4): job('nu%s.%d' % (m, s), INJECT='near', STAGE='factor', ROW='u', MAG=m, SEED=s)
if group == 'sampled':
    for m in mags:
        for s in (1, 2): job('ns%s.%d' % (m, s), INJECT='near', STAGE='factor', ROW='s', MAG=m, SEED=s)
if group == 'far':
    for m in ('1e-6', '1e-3', '1'):
        for s in (1, 2, 3): job('small%s.%d' % (m, s), INJECT='nearsmall', STAGE='factor', ROW='u', MAG=m, SEED=s)
    for m in ('1e-9', '1e-6', '1e-3', '1e-1'):
        for s in (1, 2, 3):
            job('fru%s.%d' % (m, s), INJECT='farrow', STAGE='factor', ROW='u', MAG=m, SEED=s)
            job('fc%s.%d' % (m, s), INJECT='farcol', STAGE='factor', ROW='u', MAG=m, SEED=s)
            job('tr%s.%d' % (m, s), INJECT='translation', STAGE='factor', MAG=m, SEED=s)
        for s in (1, 2): job('frs%s.%d' % (m, s), INJECT='farrow', STAGE='factor', ROW='s', MAG=m, SEED=s)
if group == 'other':
    for s in (1, 2, 3, 4):
        job('ordA.%d' % s, INJECT='order', STAGE='assembly', SEED=s); job('ordF.%d' % s, INJECT='order', STAGE='factor', SEED=s)
        job('trav.%d' % s, INJECT='traversal', STAGE='factor', SEED=s)
    for m in ('1e-3', '1e-1', '10'):
        for s in (1, 2): job('inv%s.%d' % (m, s), INJECT='inverse', STAGE='factor', MAG=m, SEED=s)
    for m in ('1e-6', '1e-3'):
        for s in (1, 2): job('exact%s.%d' % (m, s), INJECT='exact', STAGE='factor', MAG=m, SEED=s)
    for m in ('1e-9', '1e-6', '1e-3'):
        for s in (1, 2): job('xout%s.%d' % (m, s), INJECT='xout', MAG=m, SEED=s)
    job('nan', INJECT='nan')
    for st in ('assembly', 'solve'):
        job('nu3-%s' % st, INJECT='near', STAGE=st, ROW='u', MAG='1e-3', SEED=1); job('fr3-%s' % st, INJECT='farrow', STAGE=st, ROW='u', MAG='1e-3', SEED=1)
    job('cancel', INJECT='cancel', STAGE='solve'); job('memF', INJECT='memory', STAGE='factor'); job('memS', INJECT='memory', STAGE='solve')
    job('twice', TWICE=1); job('replay', FREQS='1,1.07,1'); job('clean1')
print('\n'.join(J))
