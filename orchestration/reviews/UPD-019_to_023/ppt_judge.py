"""Compare the answers with a plain rule that uses nothing from GRIM. Usage: ppt_judge.py FILE..., files written by ppt_cases.py"""
import collections, json, math, sys
INF = float('inf')


def ok(v): return v is not None and v >= 0
def db(v): return None if v is None or v <= 0 else 10 * math.log10(v)
def same(a, b): return (a is None and b is None) or (a is not None and b is not None and abs(a - b) < 2e-4)


def population(az, column, common):
    """[(azimuth, power)] that count, and all looks. Azimuth ends of one full turn are one direction."""
    looks = [(a, column[i]) for i, a in enumerate(az) if a in common]
    low, high = min(common), max(common)
    if high - low != 360: return looks, looks
    ends = [(a, v) for a, v in looks if a in (low, high)]          # in stored order
    chosen = ends[0] if ok(ends[0][1]) or not ok(ends[1][1]) else ends[1]
    rest = [(a, v) for a, v in looks if a not in (low, high)]
    return rest + [(low, chosen[1])], rest + [(low, v) for a, v in ends]


def filled(az, column, common):
    """The first look of the repeated direction is missing and the second one stands in for it."""
    low, high = min(common), max(common)
    ends = [column[i] for i, a in enumerate(az) if a in (low, high) and a in common]
    return high - low == 360 and not ok(ends[0]) and ok(ends[1])


def reduce(values, how, q=90., smooth=False):
    v = sorted(values); n = len(v)
    if how == 'mean': return math.fsum(v) / n
    if how == 'median': return (v[(n - 1) // 2] + v[n // 2]) / 2
    if how == 'max': return v[-1]
    if smooth:
        place = q / 100 * (n - 1); i = min(int(place), n - 1); j = min(i + 1, n - 1)
        return v[i] + (v[j] - v[i]) * (place - i)
    return v[max(math.ceil(round(q * n / 100, 9)), 1) - 1]


wrong, seen = collections.Counter(), collections.Counter()
examples = {}


def check(name, good, case, text=''):
    seen[name] += 1
    if not good:
        wrong[name] += 1
        examples.setdefault(name, (case['case'], case['sweep'], case['unit'], case['dtype'], text))


for path in sys.argv[1:]:
    for case in json.load(open(path)):
        sets, answers, f = case['sets'], case['answers'], case['f']
        common = set(sets[0][0])
        for az, _ in sets[1:]: common &= set(az)
        low, high = min(common), max(common)
        turn = high - low == 360
        directions = len(common) - turn
        pops = [[population(az, [row[k] for row in power], common) for k in range(len(f))] for az, power in sets]
        empty = any(not any(ok(v) for _, v in once) for per in pops for once, _ in per)
        if any(isinstance(answers[k], str) for k in answers if k not in ('band', 'cut', 'warning', 'band warning')) or empty:
            kinds = {k: answers[k] for k in ('cdf', 'exceedance', 'mean', 'median', 'max', 'percentile')}
            check('refused only without valid samples', empty and all(isinstance(v, str) for v in kinds.values()), case, str(kinds)[:300])
            continue
        for k, freq in enumerate(f):
            lost = any(sum(ok(v) for _, v in per[k][0]) < directions for per in pops)
            # Distributions, here and in Plotting, also mention a first look that the second one replaces.
            mentioned = lost or any(filled(az, [row[k] for row in power], common) for az, power in sets)
            for kind in ('cdf', 'exceedance'):
                panel = answers[kind][k]
                check(f'{kind}: number of azimuths', panel['note'].startswith(f'{directions} common azimuths'), case, panel['note'])
                check(f'{kind}: note on invalid samples', ('Invalid' in panel['note']) == mentioned, case, panel['note'])
                for per, series in zip(pops, panel['series']):
                    want = sorted((v for _, v in per[k][0] if ok(v)))
                    zeros = sum(v == 0 for v in want)
                    check(f'{kind}: count', series['n'] == len(want), case, f"{series['n']} {len(want)}")
                    want = [db(v) for v in want if v > 0]
                    inner = [x for x in series['x'][1:-1] if x is not None]  # the first and last points only extend the curve
                    distinct = sorted(set(round(x, 3) for x in inner))
                    check(f'{kind}: levels', distinct == sorted(set(round(x, 3) for x in want)) or
                          all(min(abs(a - b) for b in inner) < 2e-4 for a in want) and all(min(abs(a - b) for a in want) < 2e-4 for b in inner),
                          case, f'{inner[:4]} {want[:4]} {len(inner)} {len(want)} zeros {zeros}')
                    # the curve's height at each level
                    n = len(want) + zeros
                    for x, y in zip(series['x'], series['y']):
                        if x is None or y is None: continue
                        below = zeros + sum(w < x - 2e-4 for w in want); upto = zeros + sum(w < x + 2e-4 for w in want)
                        lo_, hi_ = (100 * below / n, 100 * upto / n) if kind == 'cdf' else (100 * (n - upto) / n, 100 * (n - below) / n)
                        check(f'{kind}: height', lo_ - 1e-3 <= y <= hi_ + 1e-3, case, f'{x} {y} {lo_} {hi_}')
            edges = [low]
            while edges[-1] + case['width'] < high - 1e-6: edges.append(edges[-1] + case['width'])
            edges.append(high)
            for how in ('mean', 'median', 'max', 'percentile'):
                panel = answers[how][k]
                check(f'sectors {how}: number of azimuths', panel['note'].startswith(f'{directions} common azimuths'), case, panel['note'])
                check(f'sectors {how}: note on invalid samples', ('Invalid' in panel['note']) == lost, case, panel['note'])
                for per, series in zip(pops, panel['series']):
                    looks = [(a, v) for a, v in per[k][1 if how == 'max' else 0] if ok(v)]
                    want = []
                    for i, (a, b) in enumerate(zip(edges, edges[1:])):
                        inside = [v for x, v in looks if a - 1e-6 <= x and (x < b - 1e-6 or (i == len(edges) - 2 and x <= b + 1e-6))]
                        want.append(db(reduce(inside, how)) if inside else None)
                    got = series['y'][::3]
                    check(f'sectors {how}: levels', len(got) == len(want) and all(map(same, got, want)), case,
                          f"width {case['width']} got {got[:4]} want {want[:4]} {len(got)} {len(want)}")
        # azimuth band
        lo, hi, q, smooth = case['band']
        inside = {a for a in common if (lo <= a <= hi if lo <= hi else a >= lo or a <= hi)}
        if turn and inside & {low, high}: inside |= {low, high}
        answer = answers['band']
        if lo == hi:
            check('band: refused with two equal limits', isinstance(answer, str) and 'distinct' in answer, case, str(answer)[:200]); continue
        if min(lo, hi) < low or max(lo, hi) > high:
            check('band: refused outside the common range', isinstance(answer, str) and 'outside the stored azimuth range' in answer, case, str(answer)[:200]); continue
        if not inside:
            check('band: refused when empty', isinstance(answer, str), case, str(answer)[:200]); continue
        bands = [[population(az, [row[k] for row in power], inside)[0] for k in range(len(f))] for az, power in sets]
        want = [[(db(reduce([v for _, v in once if ok(v)], 'percentile', q, smooth)) if any(ok(v) for _, v in once) else None) for once in per] for per in bands]
        nothing = any(not any(ok(v) for once in per for _, v in once) for per in bands)
        if isinstance(answer, str):
            check('band: refused only without valid samples', nothing, case, answer[:200]); continue
        check('band: levels', all(len(s['y']) == len(w) and all(map(same, s['y'], w)) for s, w in zip(answer['series'], want)), case,
              f"band {case['band']} got {[s['y'] for s in answer['series']]} want {want}")
        number = len(inside) - (max(inside) - min(inside) == 360)
        check('band: number of samples', f'({number} common samples' in answer['title'], case, f"{number} {answer['title']}")
        # warnings
        for name, chosen in (('warning', common), ('band warning', inside)):
            if name not in answers: continue
            expected = 0
            for az, power in sets:
                if max(chosen) - min(chosen) != 360: continue
                a, b = power[az.index(min(chosen))], power[az.index(max(chosen))]
                pairs = [(x, y) for x, y in zip(a, b) if ok(x) and ok(y)]
                top = max((v for p in pairs for v in p), default=0)
                if top > 0:
                    worst = max(abs(10 * math.log10(max(x, top * 1e-4) / max(y, top * 1e-4))) for x, y in pairs)
                    expected += worst > .1
            check(name, len(answers[name]) == expected if not isinstance(answers[name], str) else False, case, f'{answers[name]} expected {expected}')
for name in seen: print(f'{seen[name]:8d} checked {wrong[name]:6d} wrong  {name}')
for name, example in examples.items(): print('\nFIRST WRONG', name, '|', str(example)[:900])
