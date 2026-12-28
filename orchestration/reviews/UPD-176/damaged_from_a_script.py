"""Damaged response files in a build without the window: Vehicle(...).build(...) in a script, and the command line.

    PYTHONPATH=CHECKOUT:CHECKOUT/tools/GHOST python damaged_from_a_script.py OUT FILES

FILES is a folder that UPD-123/rocket_files.py has written. Each response of the rocket is damaged in 16 ways. A script ends with an
error in any case; right means that the error names the file. Nothing may be saved.
"""
import collections
import io
import random
import re
import shutil
import struct
import sys
import zipfile
from pathlib import Path

io_177, random_177, zipfile_177 = io, random, zipfile
text = (Path(__file__).resolve().parent / 'damaged_in_window.py').read_text(encoding='utf-8')
exec(compile(text[text.index('\ndef in_directory('):text.index('\ndef tried(')] + '\n' + text[text.index('\nKINDS = {'):text.index('\ndef raw_177(')], 'kinds', 'exec'), globals())
from GRIM_Backend.assembly.headless import Vehicle                          # noqa: E402

place, files = Path(sys.argv[1]).resolve() / 'from a script', Path(sys.argv[2]).resolve()
shutil.rmtree(place, ignore_errors=True); place.mkdir(parents=True)
for file in files.iterdir():
    if file.is_file():
        shutil.copy(file, place / file.name)


def build(name):
    vehicle = Vehicle(str(place / 'rocket.grim'), str(place / 'rocket.stl'))
    vehicle.add_3d_part(str(place / 'inlet.grim'), name='Inlet')
    vehicle.add_3d_part(str(place / 'latch.grim'), str(place / 'latches.csv'), name='Latch')
    vehicle.add_line(str(place / 'joint.grim'), str(place / 'joint.csv'), name='joint')
    return vehicle.build(str(place / name), acknowledge_warnings=True)


build('whole.grim')
print('the vehicle can be built:', (place / 'whole.grim').is_file())
wrong, told = 0, collections.Counter()
for name in ('rocket.grim', 'inlet.grim', 'latch.grim', 'joint.grim'):
    whole = (place / name).read_bytes()
    for number, (how, change) in enumerate(KINDS.items()):
        out = f'{Path(name).stem} {number}.grim'
        (place / name).write_bytes(change(whole))
        try:
            build(out); said, kind = 'no error', ''
        except Exception as exc:
            said, kind = ' '.join(str(exc).split()), type(exc).__name__
        (place / name).write_bytes(whole)
        saved = [each.name for each in place.glob(f'{Path(name).stem} {number}*')]
        right = name in said and not saved
        wrong += not right
        told[f'{"right" if right else "WRONG"} {name}: {kind}: {re.sub(re.escape(str(place)) + ".", "", said)[:170]}' + (f'; saved {saved}' if saved else '')] += 1
for line, count in sorted(told.items()):
    print(f'{count:4d} {line}')
print(f'=== {wrong} WRONG')
