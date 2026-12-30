"""touchstone_random.py CHECKOUT SEED COUNT: random two-port Touchstone files of version 1 and 2, whole and damaged. A whole file must be read completely, a damaged one refused. What counts is a damaged file that is read in part without a word."""
import collections, pathlib, sys, tempfile
sys.dont_write_bytecode = True; tree, seed, count = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); sys.path[:0] = [tree+'/tools/FREDDY']
import numpy as np
from ibc.s_parameters import read_s_parameters
rng = np.random.default_rng(seed); folder = pathlib.Path(tempfile.mkdtemp()); seen, shown = collections.Counter(), []
UNIT = dict(hz=1e9, khz=1e6, mhz=1e3, ghz=1.)
for number in range(count):
    n, version = int(rng.integers(3, 40)), int(rng.integers(1, 3)); f = np.sort(rng.uniform(1, 40, n)); down = rng.random() < .2; f = f[::-1] if down else f
    unit, form = rng.choice(list(UNIT)), rng.choice(['ri', 'ma', 'db']); s = rng.uniform(.01, .9, (n, 4))*np.exp(1j*rng.uniform(-np.pi, np.pi, (n, 4)))
    pair = {'ri': lambda v: (v.real, v.imag), 'ma': lambda v: (abs(v), np.degrees(np.angle(v))), 'db': lambda v: (20*np.log10(abs(v)), np.degrees(np.angle(v)))}[form]
    rows = [' '.join(f'{x:.9g}' for x in (a*UNIT[unit], *(y for v in b for y in pair(v)))) for a, b in zip(f, s)]
    low = f.min()*UNIT[unit]; noise = [' '.join(f'{x:.6g}' for x in (g, 2., .3, 40., .5)) for g in np.linspace(low, low*1.5, int(rng.integers(1, 6)))] if rng.random() < .5 else []
    damage = rng.choice(['none', 'cut row', 'half row repeated', 'row missing', 'end missing', 'row twice']); at = int(rng.integers(1, n-1)); kept = list(rows)
    if damage == 'cut row': kept[at] = ' '.join(rows[at].split()[:int(rng.integers(1, 9))])
    if damage == 'half row repeated': kept.insert(at+1, ' '.join(rows[at].split()[:int(rng.choice([5, 5, 3, 7]))]))
    if damage == 'row missing': del kept[at]
    if damage == 'end missing': kept = kept[:at+1]; noise = []
    if damage == 'row twice': kept.insert(at, rows[at])
    head = f'# {unit} S {form} R 50'
    text = [head, *kept, *noise] if version == 1 else ['[Version] 2.0', head, '[Number of Ports] 2', '[Two-Port Data Order] 21_12', f'[Number of Frequencies] {n}', *([f'[Number of Noise Frequencies] {len(noise)}'] if noise else []), '[Network Data]', *kept, *(['[Noise Data]', *noise] if noise else []), *([] if damage == 'end missing' else ['[End]'])]
    text = [x for line in text for x in ([line] if rng.random() < .9 else ['! a comment', '', line+' ! more'])]
    path = folder/f'{number}.{"s2p" if version == 1 else "ts"}'; path.write_text('\n'.join(text)+'\n')
    try: got = read_s_parameters(path); result = 'read completely' if len(got.freq_ghz) == n and np.allclose(np.sort(got.freq_ghz), np.sort(f), rtol=1e-6) else f'READ IN PART'
    except ValueError as error: result, got = 'refused', str(error)
    except Exception as error: result, got = type(error).__name__, str(error)
    seen[(f'version {version}', damage, result)] += 1
    if result == 'READ IN PART' and not (version == 1 and damage in ('row missing', 'end missing')) or damage == 'none' and result != 'read completely' or result not in ('READ IN PART', 'refused', 'read completely'):
        shown.append(f'   {number}: version {version}, {damage}, {n} rows{", downward" if down else ""}, {len(noise)} noise rows: {result}, {got if isinstance(got, str) else len(got.freq_ghz)}')
    path.unlink()
print(tree.rsplit('/', 1)[-1]); [print('  ', *key, value) for key, value in sorted(seen.items())]; print(f'{len(shown)} files that should have been read or refused'); print('\n'.join(shown[:8]))
