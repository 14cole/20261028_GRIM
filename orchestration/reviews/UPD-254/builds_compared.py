"""The vehicles of UPD-167/same_builds.py, built by the version before (OLD) and with UPD-254 (NEW): which of them differ, and in what.

builds_compared.py FILES OLD NEW

Without the check box on a line, nothing may differ but the words of the advice about slanted looks. With it, only the field may.
"""
import collections
import json
import re
import sys
from pathlib import Path

import numpy as np

files, old, new = map(Path, sys.argv[1:4])
listed = json.loads((files/'vehicles.json').read_text(encoding='utf-8'))
before, after = (json.loads((each/'results.json').read_text(encoding='utf-8'))['results'] for each in (old, new))
fields = [np.load(each/'fields.npz') for each in (old, new)]
ADVICE = re.compile(r'If the feature is (bare metal|a gap)|are corrected for that|slanted looks"')
counts, wrong, words, sizes = collections.Counter(), [], collections.Counter(), []
for number, (vehicle, was, now) in enumerate(zip(listed, before, after)):
    box = any(part['what'] == 'line' and part['correct_slant'] for part in vehicle['parts'])
    group = 'box checked on a line' if box else 'no box'
    counts[group] += 1
    counts[group + ', refused'] += 'refused' in was
    for key in ('refused', 'said', 'asked', 'notes'):
        if was.get(key) != now.get(key):
            wrong.append((number, key, was.get(key), now.get(key)))
    a, b = was.get('warnings') or [], now.get('warnings') or []
    for text in [t for t in a if t not in b]:
        (words if ADVICE.search(text) else collections.Counter())['before: ' + re.sub(r"'[^']*'|[\d.]+", '#', text)] += 1
        if not ADVICE.search(text):
            wrong.append((number, 'warning gone', text, ''))
    for text in [t for t in b if t not in a]:
        words['now:    ' + re.sub(r"'[^']*'|[\d.]+", '#', text)] += 1
        if not ADVICE.search(text):
            wrong.append((number, 'warning new', '', text))
    if len(a) != len(b):
        wrong.append((number, 'number of warnings', a, b))
    for name in ('vehicle', 'parts', 'again', 'again, parts'):
        if was.get(name) != now.get(name):
            counts[f'{group}, other arrays in "{name}"'] += 1
            if not box:
                wrong.append((number, name, 'field', 'differs'))
            key = f'{number} {name}'
            if name == 'parts' and key in fields[0] and fields[0][key].shape == fields[1][key].shape:
                x, y = fields[0][key], fields[1][key]
                sizes.append(10*np.log10(np.nanmean(abs(y)**2)/np.nanmean(abs(x)**2)))
print(dict(counts))
print('words of the advice:')
for text, count in words.most_common():
    print(f'   {count:4} {text[:330]}')
if sizes:
    print(f'average level of the added parts with the box, now less before: {min(sizes):+.2f} to {max(sizes):+.2f} dB, median {np.median(sizes):+.2f}')
print(f'{len(wrong)} WRONG')
for entry in wrong[:20]:
    print('  ', *(str(x)[:300] for x in entry), sep=' | ')
