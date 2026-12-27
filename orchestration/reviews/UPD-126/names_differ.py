"""UPD-126: does the legend of the I/Q views tell every two names apart?

    python names_differ.py CHECKOUT [SECONDS]

Makes up sets of names, most of them alike as the runs of one day are, and looks for entries that are the same.
Then the longest names that a file can have, with the difference where it is cut first.
"""
import pathlib
import random
import sys
import time

checkout = pathlib.Path(sys.argv[1]).resolve()
sys.path[:0] = [str(checkout), str(checkout / 'tools' / 'GHOST')]
from GRIM_Backend.ui.iq_analysis import _shared_and_own  # noqa: E402

chance = random.Random(7)
WORDS = ('sounding rocket with four fins plate of 10 by in run 1 2 3 11 12 smoothed and calibrated the sphere door open shut latch '
         'A B C range3 el0 az_45 HHVV final v2 [PC (0.3, -0.2, 0.1) in] … α=30° $0.1$').split(' ')
GAPS = [' ', '_', ', ', ' - ', '-', ';', '/', '  ', '.', '']


def any_name():
    return ''.join(chance.choice(WORDS) + chance.choice(GAPS) for _ in range(chance.randint(1, 14))).strip() or 'x'


def related(count):
    """Names that share all but one or two words."""
    base, names = [(chance.choice(WORDS), chance.choice(GAPS)) for _ in range(chance.randint(4, 16))], set()
    while len(names) < count:
        words = list(base)
        for _ in range(chance.randint(1, 2)):
            at = chance.randrange(len(words))
            words[at] = (chance.choice(WORDS) + str(chance.randint(0, 99)), words[at][1])
        names.add(''.join(word + gap for word, gap in words).strip())
    return list(names)


def labels(names, channels=None):
    return tuple(f'{name} | {channel} | azimuth=0 deg, elevation=0 deg' for name, channel in zip(names, channels or ['HH'] * len(names)))


end, tried, equal, longest, slowest = time.time() + float(sys.argv[2] if len(sys.argv) > 2 else 30), 0, [], 0, 0.
while time.time() < end:
    count = chance.randint(2, 12)
    names = related(count) if chance.random() < .7 else list({any_name() for _ in range(count)})
    if len(names) < 2:
        continue
    said = labels(names, [chance.choice(('HH', 'VV')) for _ in names] if chance.random() < .3 else None)
    began = time.perf_counter()
    own = _shared_and_own(said)[1]
    slowest = max(slowest, time.perf_counter() - began)
    tried, longest = tried + 1, max(longest, *map(len, own))
    if len(set(own)) != len(set(said)):
        equal.append((names, own))
print('WRONG' if equal else 'right', f'{tried} made-up sets: {len(equal)} with equal entries; the longest entry has {longest} characters, the slowest set took {1000 * slowest:.0f} ms')
for names, own in equal[:3]:
    print('    ', names, own)

wrong = bool(equal)
for title, names in {
    'one word of 240 letters, one letter in the middle differs': ['a' * 120 + letter + 'b' * 119 for letter in 'ABCDE'],
    '50 runs, one word of 240 letters': ['a' * 118 + f'{n:03d}' + 'b' * 119 for n in range(50)],
    'one word of 240 letters, two places differ': ['a' * 60 + str(n % 4) + 'b' * 120 + str(n // 4) + 'c' * 58 for n in range(16)],
    '40 words, two of them differ': [' '.join(f'x{(n % 4, n // 4)[k == 30]}' if k in (10, 30) else f'word{k}' for k in range(40)) for n in range(16)],
    '1,000 runs of two bodies': [f'{body}, run {n}, smoothed and calibrated with the 12 in sphere' for body in ('sounding rocket with four fins', 'plate of 10 by 10 in') for n in range(500)],
    'blanks and signs': ['   ', ' | ', '||', '-', '_', ', ,'],
}.items():
    began = time.perf_counter()
    own = _shared_and_own(labels(names))[1]
    bad = len(set(own)) != len(names)
    wrong |= bad
    print('WRONG' if bad else 'right', f'{title}: {len(set(own))} of {len(names)} entries differ, {1000 * (time.perf_counter() - began):.0f} ms')
sys.exit(wrong)
