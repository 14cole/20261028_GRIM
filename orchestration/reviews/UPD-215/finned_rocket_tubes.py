"""Bounces on a rocket with four fins: is the field as good as before, against 16 times as many tubes?

usage: finned_rocket_tubes.py CHECKOUT OUT.npz [GHZ]        the fields, with GRIM's own number of tubes and with 16 times as many
       finned_rocket_tubes.py compare BEFORE.npz AFTER.npz

Rocket 1.6 m long, 0.2 m wide, ogive nose, four fins, bare metal, all bounces, elevations 0 and 15 degrees.
"""
import sys, time
import numpy as np
from pathlib import Path

if sys.argv[1] == 'compare':
    old, new = (np.load(name) for name in sys.argv[2:4])
    db = lambda F: 10*np.log10(4*np.pi*np.maximum(np.abs(F)**2, 1e-30)); az = old['az']
    for what, one, two in (('before and after, GRIM\'s own number of tubes', old['own'], new['own']),
                           ('before and after, 16 times as many', old['many'], new['many']),
                           ('before, own number against 16 times as many', old['own'], old['many']),
                           ('after, own number against 16 times as many', new['own'], new['many']),
                           ('before, own number against 16 times as many of after', old['own'], new['many'])):
        off = np.abs(db(one)-db(two)); field = 10*np.log10(np.sum(np.abs(one-two)**2)/np.sum(np.abs(two)**2))
        print(f'{what:56s} field off by {field:6.1f} dB; looks off by more than 0.5 dB {100*np.mean(off > .5):3.0f}%, by more than 3 dB {100*np.mean(off > 3):3.0f}%, at most {off.max():.1f} dB')
        level = lambda F, lo, hi: 10*np.log10(4*np.pi*np.mean(np.abs(F[(az >= lo) & (az <= hi)])**2, axis=0))
        print('    averages', ' | '.join(f'{lo}-{hi}: ' + '/'.join(f'{v:+.2f}' for v in level(one, lo, hi)-level(two, lo, hi)) for lo, hi in ((0, 30), (31, 75), (76, 105), (106, 149), (150, 180))), 'dB VV/HH')
    raise SystemExit
root = Path(sys.argv[1]).resolve(); out = Path(sys.argv[2]).resolve()
sys.path[:0] = [str(root), str(root/'tools'/'GHOST'), str(Path(__file__).resolve().parents[2]/'cross_review/results/second_round/scripts')]
ghz = float(sys.argv[3]) if len(sys.argv) > 3 else 4.
sys.argv = [sys.argv[0], 'x']
from po_bodies import rocket, rot
from GRIM_Backend.po.calculation import mesh_estimate as me
T, line, n = rocket(sides=48, fins=4, L=1.6, R=.1, nose=.4, step=.05); T = T@rot((0, 0, 1), 3.).T
az = np.tile(np.arange(0, 181, 2.), 2); up = np.repeat([0., 15.], len(az)//2); a, e = np.radians(az), np.radians(up)
looks = np.stack([np.sin(a)*np.cos(e), np.sin(e), np.cos(a)*np.cos(e)], 1); got = {'az': az}
for name, across, most in (('own', me._TUBES_ACROSS, me._MAX_TUBES), ('many', 4*me._TUBES_ACROSS, 16*me._MAX_TUBES)):
    me._TUBES_ACROSS, me._MAX_TUBES = across, most; begun = time.time()
    got[name] = me.MeshBody(me.MeshShape(T)).fields(looks, np.array([ghz]), workers=1)[:, 0, :2]
    print(f'{root.name}, {ghz:g} GHz, {len(T)} triangles, {name}: {time.time()-begun:.0f} s', flush=True)
    np.savez(out, **got)
