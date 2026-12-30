"""bare_lines.py CHECKOUT SEED COUNT

The plate without the fastener, for random drawings: does every line of the skin go on from the axis to the rim without a hole or an
overlap, and does it hold every point of the fastener's level faces? Drawings only, nothing is solved. A few seconds.
"""
import os, sys
tree = os.path.abspath(sys.argv[1])
sys.path[:0] = [tree, tree + '/tools/GHOST', os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../cross_review/results/second_round/scripts')]
import numpy as np
from ghost_kit import snapshot
from ghost_backend.bor import fastener
rng = np.random.default_rng(int(sys.argv[2])); bad = made = level = refused = 0


def split(points):
    out = [points[0]]
    for a, b in zip(points, points[1:]):
        cuts = np.sort(rng.uniform(.1, .9, rng.integers(0, 3)))
        out += [(a[0] + (b[0] - a[0]) * c, a[1] + (b[1] - a[1]) * c) for c in cuts] + [b]
    return out if rng.random() < .5 else points


def seg(props, points):
    n = rng.choice(['0', '-25', '-40', '3', '0', '0']); points = split(points)
    return (props.replace(' N ', f' {n} '), points, False)


for number in range(int(sys.argv[3])):
    R, T = rng.uniform(.05, .4), rng.uniform(.01, .08); w, d = rng.uniform(.002, .03), rng.uniform(.003, .08); far = R + w + rng.uniform(.02, .4)
    kind = rng.integers(0, 6)
    if kind == 0: parts, media = [seg('2 N 0 0 0', [(0., 0.), (R, 0.), (R, -d), (R + w, -d), (R + w, 0.), (far, 0.)])], ''
    elif kind == 1: h = rng.uniform(.001, .05); parts, media = [seg('2 N 0 0 0', [(0., h), (R, h), (R, 0.), (far, 0.)])], ''
    elif kind == 2:
        r = R * rng.uniform(.2, .8); parts, media = [seg('2 N 0 0 0', [(0., -d), (r, -d), (r, 0.), (R, 0.), (R, -d), (R + w, -d), (R + w, 0.), (far, 0.)])], ''
    elif kind == 3:
        parts = [seg('4 N 0 1 0', [(0., -T), (R, -T)]), seg('4 N 0 2 0', [(R, -T), (R + w, -T)]), seg('4 N 0 1 0', [(R + w, -T), (far, -T)]), seg('3 N 0 1 0', [(0., 0.), (R, 0.)]),
                 seg('3 N 0 2 0', [(R, 0.), (R + w, 0.)]), seg('3 N 0 1 0', [(R + w, 0.), (far, 0.)]), seg('5 N 0 2 1', [(R, 0.), (R, -T)]), seg('5 N 0 1 2', [(R + w, 0.), (R + w, -T)])]
        media = '1 8 -0.5 1.5 -0.8\n2 3 -0.05 1 0'
    elif kind == 4:
        parts = [seg('4 N 0 1 0', [(0., -T), (R, -T)]), seg('2 N 0 0 0', [(R, -T), (R, -T - d), (R + w, -T - d), (R + w, -T)]), seg('4 N 0 1 0', [(R + w, -T), (far, -T)]),
                 seg('3 N 0 1 0', [(R + w, -T), (R, -T)]), seg('3 N 0 1 0', [(0., 0.), (far, 0.)])]; media = '1 8 -0.5 1.5 -0.8'
    else:
        H = rng.uniform(.01, .08); parts = [seg('4 N 0 2 0', [(0., -H - T), (R, -H - T)]), seg('5 N 0 3 2', [(0., -H), (R, -H)]), seg('5 N 0 1 2', [(R, -H), (R, -H - T)]), seg('3 N 0 3 0', [(0., 0.), (far, 0.)]),
                 seg('5 N 0 3 1', [(R, -H), (far, -H)]), seg('4 N 0 1 0', [(R, -H - T), (far, -H - T)])]; media = '1 8 -0.5 1.5 -0.8\n2 8.4 -0.525 1.5 -0.8\n3 1.05 0 1 0'
    turned = []
    for props, points, closed in parts:           # a line drawn the other way: the materials change sides only for TYPE 5
        if rng.random() < .3 and props.split()[0] == '5':
            a = props.split(); a[3], a[4] = a[4], a[3]; props, points = ' '.join(a), points[::-1]
        turned.append((props, points, closed))
    snap = snapshot(turned, dielectrics=media)
    try: skin = fastener.read_drawing(snap)
    except ValueError as problem: refused += 1; print(number, kind, 'refused:', str(problem)[:120]); continue
    wave = 1.18; radius = fastener.plate_radii(skin, wave)[0]
    bare, whole = (fastener.plate(snap, skin, radius, wave, present) for present in (False, True)); made += 1
    faces = [(p['x1'], p['x2'], p['y1']) for s in whole['segments'][:len(skin.fastener)] for p in s['point_pairs'] if abs(p['y1'] - p['y2']) < 1e-12]
    for _, height, _ in skin.lines:
        got = sorted(tuple(sorted((p['x1'], p['x2']))) for s in bare['segments'] for p in s['point_pairs'] if abs(p['y1'] - height) < 1e-12 and abs(p['y2'] - height) < 1e-12)
        ends = [0.] + [b for _, b in got]; holes = [round(a - e, 9) for (a, _), e in zip(got, ends) if abs(a - e) > 1e-9]
        corners = {round(x, 9) for piece in got for x in piece}
        mine = [f for f in faces if abs(f[2] - height) < 1e-12]; level += len(mine)
        lost = [f for f in mine if round(f[0], 9) not in corners or round(f[1], 9) not in corners]
        if holes or abs(got[-1][1] - radius) > 1e-9 or lost: bad += 1; print(number, kind, 'height', height, 'holes', holes, 'lost', lost[:2])
print(f'{made} drawings, {refused} refused, {level} level faces, {bad} lines wrong')
