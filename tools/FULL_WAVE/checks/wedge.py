"""Vary meridian sampling, quadrature and rim projection on an explicit layered bicone."""
from argparse import ArgumentParser
from dataclasses import replace
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import numpy as np

from fullwave import cyclic, solve
from fullwave.topology import check
from .bevel_report import lookup
from .bevel_wave import surface
from .metrics import report, score


def align(profile, h, cancel=None, *, surround=False):
    """Project material breakpoints to the interior of nearby straight strips."""
    points = profile.points
    labels = [set() for _ in points]
    for a, b, key in profile.strips:
        labels[a].add(key)
        labels[b].add(key)
    result = list(points)
    strips = []
    for a, b, key in profile.strips:
        check(cancel)
        x, y = points[a], points[b]
        l = np.linalg.norm(y-x)
        t = (y-x) / l
        s = (points-x) @ t
        distances = np.linalg.norm((points-x) - t*s[:, None], axis=1)
        hits = np.flatnonzero((distances <= .85*h) & (distances > 0) &
                              (s > .25*h) & (s < l-.25*h) & (points[:, 0] > 0))
        links = [a]
        used = [0., l]
        for i in hits[np.argsort(distances[hits], kind='stable')]:
            if not labels[i].difference([key]):
                continue
            values = [s[i]]
            if surround:
                d = min(.5*h, max(.12*h, distances[i]))
                values += [s[i]-d, s[i]+d]
            for u in values:
                if 0 < u < l and min(abs(v-u) for v in used) >= .1*h:
                    used.append(u)
        for u in sorted(used[2:]):
            links.append(len(result))
            result.append(x + t*u)
        links.append(b)
        strips.extend((i, j, key) for i, j in zip(links, links[1:]))
    return replace(profile, points=np.array(result), strips=strips)


def trial(name, method, sides, quality, grading, near, plan, threads):
    obj, props = surface(name, sides, True)
    reference = lookup(name + '-G64')
    cfg = dict(threads=threads, algorithm='cyclic', mirror_rings=True,
               quality=quality, grading=grading, near_tolerance=near)
    metadata = dict(name=name, method=method, sides=sides, options=cfg, ghz=1.7)
    label = f'{name}-{method}-{sides}-{quality}-g{grading}-q{near}'
    added = []
    reduce = cyclic.reduce_lines
    def cut(profile, h, cancel):
        plain, stats = reduce(profile, h, cancel)
        aligned = plain if method == 'plain' else align(plain, h, cancel, surround=method == 'flanks')
        added.append(len(aligned.points)-len(plain.points))
        return aligned, stats

    start = perf_counter()
    try:
        with patch.object(cyclic, 'reduce_lines', cut):
            out = solve(obj, [1.7], [0.], np.arange(90., -91., -1.), options=cfg, plan=plan, **props)
    except (ValueError, ArithmeticError) as exc:
        return report('refused', start, label=label, reason=str(exc), **metadata)
    if plan:
        return report('plan', start, label=label, added=added, details=out[0], **metadata)
    field = out.field[0, :, 0]
    error = score(field[:, :2], reference)
    path = Path('scratch') / ('wedge-' + label + '.npy')
    path.parent.mkdir(exist_ok=True)
    np.save(path, field)
    report('wedge', start, label=label, details=out.diagnostics[0], save=str(path),
           cross_m=float(abs(field[:, 2:]).max()), added=added, **metadata, **error)


if __name__ == '__main__':
    p = ArgumentParser()
    p.add_argument('name', choices=['point', 'flat'])
    p.add_argument('method', choices=['plain', 'project', 'flanks'])
    p.add_argument('--sides', type=int, default=72)
    p.add_argument('--quality', choices=['survey', 'standard', 'fine'], default='standard')
    p.add_argument('--grading', type=float)
    p.add_argument('--near', type=float)
    p.add_argument('--threads', type=int, default=4)
    p.add_argument('--plan', action='store_true')
    trial(**vars(p.parse_args()))
