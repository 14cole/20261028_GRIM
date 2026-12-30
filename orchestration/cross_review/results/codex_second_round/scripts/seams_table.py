import numpy as np, sys
r = np.concatenate([np.load(f)['rows'] for f in sys.argv[1:]]); near = r[:, 5] > -20
for name, p in (('VV', 0), ('HH', 1)):
    print(name, 'looks within 20 dB of the peak of the difference, by their level for 1 m of seam:')
    for lo, hi in ((-200, -90), (-90, -80), (-80, -70), (-70, -60), (-60, -50), (-50, -40), (-40, 40)):
        g = r[near & (r[:, 1] == p) & (r[:, 2] >= lo) & (r[:, 2] < hi)]
        if len(g): print(f'   {lo:5d} to {hi:4d} dBsm: {len(g):4d} looks, {np.median(g[:, 3]):6.0f} dB against the panel, off by {np.median(abs(g[:, 4])):.2f} dB (median), at most {abs(g[:, 4]).max():.1f}, more than 1 dB {100*(abs(g[:, 4]) > 1).mean():.0f}%, more than 3 dB {100*(abs(g[:, 4]) > 3).mean():.0f}%')
    for lo, hi in ((-200, -110), (-110, -100), (-100, -90), (-90, -80), (-80, -70), (-70, -60), (-60, 0)):
        g = r[near & (r[:, 1] == p) & (r[:, 3] >= lo) & (r[:, 3] < hi)]
        if len(g): print(f'   {lo:5d} to {hi:4d} dB against the panel: {len(g):4d} looks, at most {abs(g[:, 4]).max():.1f} dB off, more than 3 dB {100*(abs(g[:, 4]) > 3).mean():.0f}%')
