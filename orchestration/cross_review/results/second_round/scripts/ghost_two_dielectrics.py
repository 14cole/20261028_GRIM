"""Round bodies in parts: an interface between two halves of the same material, a partial layer of air on metal, must not matter; a partial layer = the full one where it ends at the rim."""
from ghost_borkit import *
import sys
ang = [0., 5., 30., 60., 90., 120., 150., 180.]; lam = C0 / 2e9; f = 2.
def L(v): return np.asarray(v, float) * lam
def say(name, one, two):
    try: a = bor(one, f, ang)
    except Exception as exc: print(name, 'first REFUSED', str(exc)[:400]); return
    try: b = bor(two, f, ang)
    except Exception as exc: print(name, 'second REFUSED', str(exc)[:400]); return
    print(f"{name}: {a['seconds']:.1f}+{b['seconds']:.1f} s rel {peak(b['VV'], a['VV']):.1e} {peak(b['HH'], a['HH']):.1e} | dB VV", ' '.join(f'{x:+.2f}' for x in dbsm(b['VV']) - dbsm(a['VV'])), '| HH', ' '.join(f'{x:+.2f}' for x in dbsm(b['HH']) - dbsm(a['HH'])), [w[:150] for w in b['meta'].get('warnings', [])], flush=True)
which = sys.argv[2:]
die2 = '1 3 -0.2 1.2 -0.1\n2 3 -0.2 1.2 -0.1'
rod = L([(0, .4), (.2, .4), (.2, -.4), (0, -.4)])
if 'split' in which:       # dielectric rod cut in two at z = 0.1 (TYPE 5 disk)
    say('rod in two halves of one material', snapshot([('3 0 0 1 0', rod, False)], '', die2),
        snapshot([('3 0 0 1 0', L([(0, .4), (.2, .4), (.2, .1)]), False), ('3 0 0 2 0', L([(.2, .1), (.2, -.4), (0, -.4)]), False), ('5 0 0 2 1', L([(0, .1), (.2, .1)]), False)], '', die2))
if 'inner' in which:       # rod inside rod of the same material
    say('rod with an inner rod of the same material', snapshot([('3 0 0 1 0', rod, False)], '', die2),
        snapshot([('3 0 0 1 0', rod, False), ('5 0 0 1 2', L([(0, .2), (.1, .2), (.1, -.2), (0, -.2)]), False)], '', die2))
metal = L([(0, .4), (.2, .4), (.2, -.4), (0, -.4)])
if 'partial' in which:     # sleeve of air on the side of a metal rod, flush with nothing: from z=-.2 to .2, thickness .03
    say('metal rod with a sleeve of air', snapshot([('2 0 0 0 0', metal, False)]),
        snapshot([('2 0 0 0 0', L([(0, .4), (.2, .4), (.2, .2)]), False), ('4 0 0 1 0', L([(.2, .2), (.2, -.2)]), False), ('2 0 0 0 0', L([(.2, -.2), (.2, -.4), (0, -.4)]), False),
                  ('3 0 0 1 0', L([(.2, .2), (.23, .2), (.23, -.2), (.2, -.2)]), False)], '', '1 1 0 1 0'))
if 'real' in which:        # the same sleeve of glass, default mesh against 45 per wavelength
    def sleeve(d): return snapshot([(f'2 -{d} 0 0 0', L([(0, .4), (.2, .4), (.2, .2)]), False), (f'4 -{d} 0 1 0', L([(.2, .2), (.2, -.2)]), False), (f'2 -{d} 0 0 0', L([(.2, -.2), (.2, -.4), (0, -.4)]), False),
                  (f'3 -{d} 0 1 0', L([(.2, .2), (.23, .2), (.23, -.2), (.2, -.2)]), False)], '', '1 4 -0.5 1.5 -0.3')
    say('glass sleeve 20 against 45', sleeve(45), sleeve(20))
if 'cap' in which:         # metal rod with a glass cap that covers the whole front face: TYPE 4 on the face, flush sides
    def cap(d): return snapshot([(f'4 -{d} 0 1 0', L([(0, .3), (.2, .3)]), False), (f'2 -{d} 0 0 0', L([(.2, .3), (.2, -.4), (0, -.4)]), False), (f'3 -{d} 0 1 0', L([(0, .4), (.2, .4), (.2, .3)]), False)], '', '1 1.0000001 0 1 0')
    say('air cap on a shorter rod', snapshot([('2 0 0 0 0', L([(0, .3), (.2, .3), (.2, -.4), (0, -.4)]), False)]), cap(20))
