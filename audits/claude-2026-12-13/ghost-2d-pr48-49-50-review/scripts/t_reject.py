import sys, numpy as np
from gh import run
P49 = sys.argv[1]
EX = open(P49 + '/ghost_backend/geometry/geometries/material_examples/type1_dielectric_bridge.geo').read().replace('\r', '')
B = EX.replace('3 16 0 ', '3 8 0 ').replace('1 32 10 ', '1 16 10 ')
CARD = '-0.045 0.0 0.055 0.0'
SPLIT0 = '-0.045 0.032 -0.045 0.0\n-0.045 0.0 -0.045 -0.022'; SPLIT1 = '0.055 -0.025 0.055 0.0\n0.055 0.0 0.055 0.028'
def extra_seg(text, seg):
    return text.replace('IBCS_Resistances:', seg + '\n\nIBCS_Resistances:')
cases = {
 'baseline': B,
 'unsplit left edge': B.replace(SPLIT0, '-0.045 0.032 -0.045 -0.022'),
 'unsplit both edges': B.replace(SPLIT0, '-0.045 0.032 -0.045 -0.022').replace(SPLIT1, '0.055 -0.025 0.055 0.028'),
 'gap 1e-9 m left': B.replace(CARD, '-0.044999999 0.0 0.055 0.0'),
 'gap 1e-6 m left': B.replace(CARD, '-0.044999 0.0 0.055 0.0'),
 'overshoot 1e-6 m into body': B.replace(CARD, '-0.045001 0.0 0.055 0.0'),
 'card inside body': B.replace(CARD, '-0.1 0 -0.06 0'),
 'card crossing body': B.replace(CARD, '-0.1 .004 .06 .004'),
 'card along face (shares 2 nodes)': B.replace(CARD, '-0.045 0.032 -0.045 0.0'),
 'card along face (no shared nodes)': B.replace(CARD, '-0.045 0.02 -0.045 0.01'),
 'card along face then out': B.replace(CARD, '-0.045 0.032 -0.045 0.0\n-0.045 0.0 0.055 0.0'),
 'nested inclusion in body0': extra_seg(B, 'Segment: inc 3\nproperties: 3 4 0 2 0\n-0.10 0.0 -0.10 0.02\n-0.10 0.02 -0.08 0.02\n-0.08 0.02 -0.08 0.0\n-0.08 0.0 -0.10 0.0'),
 'inclusion flagged 2|1': extra_seg(B, 'Segment: inc 3\nproperties: 3 4 0 2 1\n-0.10 0.0 -0.10 0.02\n-0.10 0.02 -0.08 0.02\n-0.08 0.02 -0.08 0.0\n-0.08 0.0 -0.10 0.0'),
 'body0 outside medium flagged 2': B.replace('3 8 0 1 0', '3 8 0 1 2'),
 'two cards at one vertex': extra_seg(B, 'Segment: card2 1\nproperties: 1 16 10 0 0\n-0.045 0.0 0.0 0.05'),
 'T junction card on card': extra_seg(B, 'Segment: card2 1\nproperties: 1 16 10 0 0\n0.0 0.0 0.0 0.05'),
 'card to corner': B.replace(CARD, '-0.045 0.032 0.055 0.028'),
 'card both ends same body (handle)': B.replace(CARD, '-0.045 0.0 0.0 0.0\n0.0 0.0 0.0 0.06\n0.0 0.06 -0.08 0.06\n-0.08 0.06 -0.08 0.032').replace('-0.12 0.032 -0.045 0.032', '-0.12 0.032 -0.08 0.032\n-0.08 0.032 -0.045 0.032'),
 'counterclockwise body1': B.replace('0.055 -0.025 0.055 0.0\n0.055 0.0 0.055 0.028\n0.055 0.028 0.115 0.028\n0.115 0.028 0.115 -0.025\n0.115 -0.025 0.055 -0.025',
        '0.055 -0.025 0.115 -0.025\n0.115 -0.025 0.115 0.028\n0.115 0.028 0.055 0.028\n0.055 0.028 0.055 0.0\n0.055 0.0 0.055 -0.025'),
 'open type3': B.replace('0.115 -0.025 0.055 -0.025\n', ''),
 'bodies abutting (shared edge)': B.replace('-0.045 0.0 0.055 0.0', '-0.045 0.05 0.055 0.05').replace('0.055', '-0.045'),
 'sheet with material flag 1 on a face': B.replace('1 16 10 0 0', '1 16 10 1 0'),
 'pec strip added': extra_seg(B, 'Segment: p 2\nproperties: 2 8 0 0 0\n0.0 0.05 0.02 0.05'),
 'zero impedance card': B.replace('10 constant 120 -35 0 0', '10 constant 0 0 0 0'),
}
ANG = [7., 46., 84., 171., 217.]; base = None
for name, text in cases.items():
    r = run(P49, text, 1., ANG)
    if r.get('error'):
        print('%-38s REJECTED: %s' % (name, r['error'][:160].replace('\n', ' '))); continue
    v = np.r_[r['VV'][0], r['HH'][0]]
    if base is None: base = v
    print('%-38s ACCEPTED dofs %s cond %.1e  diff to baseline VV %.2e HH %.2e  warn=%d' % (name, r['dense_largest_system'], r['condition_est_max'] or 0,
          np.max(abs(v[:5]-base[:5]))/np.max(abs(base[:5])), np.max(abs(v[5:]-base[5:]))/np.max(abs(base[5:])), len(r['warnings'])), flush=True)
    for w in r['warnings'][:2]: print('      warning:', w[:200])
