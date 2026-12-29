"""Up to which radius should a rounding count as an edge? The rule with other limits, against exact solutions.

    limits.py CHECKOUT fins            long fins, round front edge, less GHOST's 2-D solver
    limits.py CHECKOUT rim GHZ         rocket body with a fillet on its rear rim, 0 to 30 degrees off the nose, less GHOST's solver for round bodies

In a row: averages in dB and the share of looks within 3 dB, for each choice of (counts in full up to, not at all from) in wavelengths of radius.
"""
import math
import sys
from pathlib import Path

ORIGIN = Path(__file__).resolve().parents[1] / 'PO_thin_edges' / 'joined_edges.py'
__file__ = str(ORIGIN)                                                      # that script looks for the ones beside it
exec(compile(ORIGIN.read_text(encoding='utf-8').split("\nif __name__ == '__main__':")[0], str(ORIGIN), 'exec'), globals())
from GRIM_Backend.po.calculation import small_roundings

LIMITS = [(1e-9, 2e-9), (.05, .1), (.1, .15), (.1, .2), (.15, .25), (.2, .3), (.3, .5)]
NAMES = ['none (main)', *(f'{a:g} to {b:g}' for a, b in LIMITS[1:])]


def each(triangles, looks, ghz):
    old = small_roundings.SMALL_RADIUS, small_roundings.LARGE_RADIUS
    try:
        for limits in LIMITS:
            small_roundings.SMALL_RADIUS, small_roundings.LARGE_RADIUS = limits
            yield fields(triangles, looks, ghz)
    finally:
        small_roundings.SMALL_RADIUS, small_roundings.LARGE_RADIUS = old


def all_fins():
    kept = {}
    print('HH and VV, mean from 0 to 30 degrees from the plane of the fin, share within 3 dB from 0 to 60 degrees; front edge in 12 facets')
    print(f'{"":28s}' + ''.join(f'{name:>25s}' for name in NAMES))
    for ratio_thick, ghz in sorted(((t, g) for t in (.25, .5, 1., 2.) for g in (1.5, 3., 6., 10.)), key=lambda x: x[0] * x[1]):
        radius = ratio_thick / 2 * ghz / WAVE
        section = fin_section(12, ratio_thick, 24)
        right, row = wings['exact'](section, ghz), []
        for name, field in zip(NAMES, each(wings['wing'](fin_section(12, ratio_thick, 12)), LOOKS, ghz)):
            off = db(field, SPAN) - right
            low = ANGLES <= 30
            here = [(off[pol][low].mean(), 100 * np.mean(np.abs(off[pol]) <= 3)) for pol in (1, 0)]
            kept.setdefault(name, []).append((radius, here))
            row.append(' '.join(f'{a:+5.1f} {b:3.0f}%' for a, b in here))
        print(f'{ratio_thick:5g} in {ghz:4g} GHz, {radius:.3f}   ' + ''.join(f'{r:>25s}' for r in row), flush=True)
    for low, high in ((0, .1), (.1, .2), (.2, .3), (.3, 1)):
        print(f'radius {low:g} to {high:g}: ' + '; '.join(
            f'{name} ' + ' / '.join(f'{np.mean([h[k][1] for r, h in rows if low <= r < high]):.0f}%' for k in (0, 1)) for name, rows in kept.items()))


def all_rims(ghz):
    rims = base('irregular_rims.py')
    nose = [tuple(map(float, p)) for p in rims['BODIES']['rocket']][:-2]
    aspects = np.arange(0., 31.)
    rims['ASPECTS'] = aspects
    t = np.radians(aspects)
    looks = np.stack([np.sin(t) * math.cos(.01), np.sin(t) * math.sin(.01), np.cos(t)], 1)
    groups = aspects <= 3, (aspects >= 3) & (aspects <= 10), (aspects >= 10)
    print('averages from 0 to 3, 3 to 10 and 10 to 30 degrees off the nose and the share of all looks, HH | VV')
    for r in sorted({.0625, .125, .25, *(round(part * WAVE / ghz, 3) for part in (.1, .15, .2, .25, .3, .4))}):
        if r * ghz / WAVE > .45:
            continue
        line = nose + arc(4 - r, -96 + r, r, 0, -90, 6) + [(0., -96.)]
        right = db(rims['exact'](np.array(line), ghz, None).T)
        print(f'  {ghz:g} GHz, radius {r:g} in = {r * ghz / WAVE:.3f} wavelength')
        for name, field in zip(NAMES, each(turned(line), looks, ghz)):
            off = db(field) - right
            print(f'    {name:14s} {told(off[1], *groups)} | {told(off[0], *groups)}', flush=True)


if __name__ == '__main__':
    all_rims(float(sys.argv[3])) if sys.argv[2] == 'rim' else all_fins()
