"""UPD-176 and the next one: damaged response files, and what the Results page would say of each. Without a window.

    PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python damaged_reading.py OUT FILE.grim [MORE.grim ...]        SEED=… NUMBER=…

Each file is damaged at random (cut off, bytes lost at the start or in the middle, bytes changed, ...) and read as the page
reads it. An error has to be told with the name of the file, and in GRIM's words.
"""
import collections
import os
import random
import re
import shutil
import sys
from pathlib import Path

import numpy as np

from GRIM_Backend.assembly import values
from GRIM_Backend.assembly.response_comparison import read_response_cuts

out = Path(sys.argv[1]); shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
draw, number, wrong = random.Random(int(os.environ.get('SEED', '1'))), int(os.environ.get('NUMBER', '600')), 0
NEW, QUESTION = hasattr(values, 'unread_response'), hasattr(values, 'reading')      # the second commit; the third
print('damaged files are named' if NEW or QUESTION else 'the version before')


def damaged(content):
    how = draw.choice(['cut', 'cut near the end', 'lost at the start', 'lost in the middle', 'bytes', 'zeros', 'directory', 'doubled'])
    content = bytearray(content)
    if how == 'cut':
        content = content[:draw.randrange(len(content))]
    elif how == 'cut near the end':
        content = content[:len(content) - draw.randrange(1, 200)]
    elif how == 'lost at the start':
        content = content[draw.randrange(1, 4000):]
    elif how == 'lost in the middle':
        at = draw.randrange(len(content)); del content[at:at + draw.randrange(1, 5000)]
    elif how == 'bytes':
        for _ in range(draw.randrange(1, 60)):
            content[draw.randrange(len(content))] = draw.randrange(256)
    elif how == 'zeros':
        at = draw.randrange(len(content)); length = draw.randrange(1, 5000)
        content[at:at + length] = bytes(len(content[at:at + length]))
    elif how == 'directory':                       # the directory of a zip file stands at its end
        for _ in range(draw.randrange(1, 12)):
            content[len(content) - draw.randrange(1, min(1500, len(content)))] = draw.randrange(256)
    else:
        content = content + content[draw.randrange(len(content)):]
    return bytes(content), how


def read(path):
    """As the page reads a file."""
    if not QUESTION:
        return read_response_cuts(path, cuts=cuts, polarization=channel)
    with values.reading(path):
        return read_response_cuts(path, cuts=cuts, polarization=channel)


def words(problem, path):
    """What the page writes, or what goes wrong while it looks for the words."""
    if not NEW:
        return values.in_words(problem)
    try:
        return values.unread_response(problem, path)
    except Exception as exc:
        return f'NO WORDS AT ALL: {type(exc).__name__}: {exc}'


for given in map(Path, sys.argv[2:]):
    with np.load(given, allow_pickle=False) as stored:
        cuts = [(float(f), float(e)) for f in np.atleast_1d(stored['frequencies']) for e in np.atleast_1d(stored['elevations'])]
        channel = str(np.atleast_1d(stored['polarizations'])[0])
    content = given.read_bytes()
    good = read_response_cuts(str(given), cuts=cuts, polarization=channel)
    told, kinds, other = collections.Counter(), collections.Counter(), 0
    for turn in range(number):
        changed, how = damaged(content)
        path = out / f'damaged {turn}.grim'
        path.write_bytes(changed)
        try:
            got = read(str(path))
        except Exception as exc:
            text = words(exc, path)
            fine = path.name in text and 'damaged' in text
            told['named as damaged' if fine else re.sub(r'\d+', 'N', text.replace(str(path), 'PATH').replace(path.name, 'NAME'))[:120]] += 1
            kinds[f'{type(exc).__name__}{"" if fine else " (not named)"}'] += 1
        else:
            same = got[0].shape == good[0].shape and np.array_equal(got[0], good[0]) and np.array_equal(got[1], good[1], equal_nan=True)
            told['read, right values' if same else 'read, OTHER VALUES'] += 1
            other += not same
        path.unlink()
    not_named = sum(count for text, count in told.items() if text not in ('named as damaged', 'read, right values'))
    wrong += bool(not_named)
    print('right' if not not_named else 'WRONG', f'{given.name}: {number} damaged files, {not_named} are not named as damaged; {dict(kinds)}')
    for text, count in told.most_common():
        print(f'   {count:5d}  {text}')
print(f'=== {wrong} WRONG')
