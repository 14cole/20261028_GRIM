"""empty_or_full.py [GHZ=3,5]: how far off is a filled gap that is drawn empty? By its depth in wavelengths of the material, with the exact solution of ring_gap.py.

Largest difference, full less empty, over looks 0 to 80 degrees from straight on, within 30 dB of the peak of each polarization.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ring_gap import levels
opt = dict(a.split('=') for a in sys.argv[1:] if '=' in a); looks = np.arange(0., 81, 5)
print('gap, frequency, material          ' + ''.join(f'{part:>16.3f}' for part in (.03, .05, .075, .1, .125, .15)) + '   wavelengths deep in the material (VV, HH)')
for wide in (.003, .012):
    for ghz in map(float, opt.get('GHZ', '3,5').split(',')):
        for eps in (3 - .05j, 8 - .2j):
            row = ''
            for part in (.03, .05, .075, .1, .125, .15):
                deep = part * 299792458. / (ghz * 1e9) / .0254 / abs(eps) ** .5; empty, full = levels(wide, deep, [1., eps], ghz, looks, count=3, reach=4)
                far = []
                for pol in ('VV', 'HH'):
                    near = np.maximum(empty[pol], full[pol]) > max(empty[pol].max(), full[pol].max()) - 30; d = (full[pol] - empty[pol])[near]; far.append(d[np.argmax(np.abs(d))])
                row += f'{far[0]:+8.1f}{far[1]:+7.1f} '
            print(f'{wide} in wide, {ghz:g} GHz, eps {eps.real:g}'.ljust(34) + row, flush=True)
