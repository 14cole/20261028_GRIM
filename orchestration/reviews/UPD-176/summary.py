"""UPD-176: what the Assembly tab says of a response file that is missing, damaged, empty or something else.

    PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python summary.py OUT FILE.grim [MORE.grim ...]        SEED=… NUMBER=…

"... was not found." must stand only for a file that isn't there. Without a window.
"""
import collections
import os
import random
import re
import shutil
import sys
import zipfile
from pathlib import Path

from GRIM_Backend.assembly.model import response_summary

out = Path(sys.argv[1]); shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True)
draw, number, wrong = random.Random(int(os.environ.get('SEED', '1'))), int(os.environ.get('NUMBER', '1500')), 0
told = collections.Counter()


def say(right, text):
    global wrong
    wrong += not right
    print('right' if right else 'WRONG', text, flush=True)


def short(text):
    return re.sub(r"\d+", 'N', re.sub(r"\S*\.grim", 'X.grim', text))[:110]


def damaged(content):
    """The file with a random damage."""
    how = draw.choice(['cut', 'cut near the end', 'bytes', 'zeros', 'directory', 'doubled', 'shifted'])
    content = bytearray(content)
    if how == 'cut':
        content = content[:draw.randrange(len(content))]
    elif how == 'cut near the end':
        content = content[:len(content) - draw.randrange(1, 200)]
    elif how == 'bytes':
        for _ in range(draw.randrange(1, 60)):
            content[draw.randrange(len(content))] = draw.randrange(256)
    elif how == 'zeros':
        at = draw.randrange(len(content)); length = draw.randrange(1, 5000)
        content[at:at + length] = bytes(len(content[at:at + length]))
    elif how == 'directory':                       # the directory of a zip file stands at its end
        for _ in range(draw.randrange(1, 12)):
            content[len(content) - draw.randrange(1, min(1500, len(content)))] = draw.randrange(256)
    elif how == 'doubled':
        content = content + content[draw.randrange(len(content)):]
    else:
        content = content[draw.randrange(1, 40):]
    return bytes(content), how


print('== files that are missing')
for path in (out / 'gone.grim', out / 'no such folder' / 'gone.grim', Path('gone.grim'), out / 'a file' / 'gone.grim', *([Path('//no-such-computer/share/gone.grim'), Path('Q:/gone.grim')] if os.name == 'nt' else [])):
    if path.parent.name == 'a file':
        (out / 'a file').write_text('x')
    text = response_summary(str(path))
    say('[Errno' not in text and '[WinError' not in text and text == 'gone.grim was not found.', f'{path}: {text}')
print('== something else under the name')
(out / 'empty.grim').write_bytes(b'')
(out / 'text.grim').write_text('azimuth,rcs\n0,1\n')
(out / 'folder.grim').mkdir()
with zipfile.ZipFile(out / 'other.grim', 'w') as archive:
    archive.writestr('readme.txt', 'nothing')
for name in ('empty.grim', 'text.grim', 'other.grim', 'folder.grim'):
    text = response_summary(str(out / name))
    say('not found' not in text or name == 'folder.grim', f'{name}: {text[:200]!r}')
print('== damaged files')
for given in map(Path, sys.argv[2:]):
    content, place = given.read_bytes(), out / f'damaged {given.name}'
    good = response_summary(str(given))
    bad = []
    for _ in range(number):
        changed, how = damaged(content)
        if place.exists():
            place.unlink()
        place.write_bytes(changed); os.utime(place, ns=(draw.randrange(10**18), draw.randrange(10**18)))
        text = response_summary(str(place))
        told['the whole summary' if text == good else 'a summary with other or fewer lines' if '\n' in text else short(text)] += 1
        if 'not found' in text or '[Errno' in text or '[WinError' in text:
            bad.append((how, text))
            shutil.copy(place, out / f'bad {len(bad)}.grim')
    say(not bad, f'{given.name}: {number} damaged files, {len(bad)} are said to be missing or show raw words {bad[:3]}')
for text, count in told.most_common():
    print(f'   {count:5d}  {text}')
print(f'=== {wrong} WRONG')
