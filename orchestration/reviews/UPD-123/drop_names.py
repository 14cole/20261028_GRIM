"""UPD-123: files dropped together whose names only resemble each other. Which CSV goes with which response, and is everything that was left out told?

    PYTHONPATH=orchestration/checks python drop_names.py CHECKOUT OUT FILES       # FILES: the folder that rocket_files.py wrote
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
exact = (HERE / 'drop.py').read_text(encoding='utf-8')
__file__ = str(HERE / 'drop.py')
exec(compile(exact[:exact.index('ALL = [')], __file__, 'exec'))
for one, two in (('latches.csv', 'rocket_latches.csv'), ('latches.csv', 'rocket_points.csv'), ('latches.csv', 'inlet_latches.csv'), ('latches.csv', 'fasteners.csv'), ('latch.grim', 'fastener.grim'), ('latch.grim', 'latch_10GHz.grim'),
                 ('latches.csv', 'latch 2.csv'), ('latch.grim', 'latch 2.grim'), ('joint.csv', 'joints.csv'), ('joint.csv', 'seams.csv'), ('joint.grim', 'seam.grim'), ('latches.csv', 'Bolt_Holes.csv'), ('latch.grim', 'bolt hole.grim'),
                 ('rocket.grim', 'vehicle.grim'), ('rocket.stl', 'vehicle.stl'), ('latch.grim', 'rocket_latch.grim')):
    shutil.copy(D / one, D / two)
(D / 'seams.csv').write_text((D / 'joint.csv').read_text().replace('3.93701', '-3.93701'))
BODY = ['rocket.grim', 'rocket.stl']


def parts(s):
    return sorted((label, placed, response) for _kind, label, placed, response in s['parts'])


def case(name, files, wanted, body='rocket.grim', before=()):
    with p.step(name):
        empty(body=False)
        if before:
            drop(list(before))
        s = drop(files)
        choose(panel.surface_units, 'inches'); choose(panel.coordinate_units, 'inches')
        s = state()
        said = ' '.join(panel.status_label.text().split())
        lost = [each for each in files if each.endswith('.grim') and each != s['body'] and each not in [part[3] for part in s['parts']] and each not in said and each not in str(windows)]
        lost += [each for each in files if each.endswith('.csv') and wanted is None and each not in said and each not in str(windows) and each not in str(questions)]
        if wanted is None:
            say(not lost and s['body'] == body, f'{name}: body {s["body"]}, parts {parts(s)}; left out without a word: {lost or "none"}')
        else:
            say(parts(s) == sorted(wanted) and s['body'] == body, f'{name}: body {s["body"]}, parts {parts(s)}' + ('' if parts(s) == sorted(wanted) else f' instead of {sorted(wanted)}'))


four = lambda label, response='latch.grim': (label, '4 points', response)
case('the body is in the name of the CSV', [*BODY, 'latch.grim', 'rocket_latches.csv'], [four('Latch')])
case('the CSV is named after the body alone', [*BODY, 'latch.grim', 'rocket_points.csv'], [four('Latch')])
case('the same, onto a vehicle that has its body', ['latch.grim', 'rocket_points.csv'], [four('Latch')], before=BODY)
case('a CSV that names two responses', [*BODY, 'latch.grim', 'inlet.grim', 'inlet_latches.csv'], None)
case('two kinds of fasteners', [*BODY, 'fasteners.csv', 'latch.grim', 'fastener.grim', 'latches.csv'], [four('Latch'), four('Fastener', 'fastener.grim')])
case('names that hold each other', [*BODY, 'latch.grim', 'latch 2.csv', 'latch 2.grim', 'latches.csv'], [four('Latch'), four('Latch 2', 'latch 2.grim')])
case('a response with its frequency in the name', [*BODY, 'latch_10GHz.grim', 'latches.csv'], [four('Latch 10GHz', 'latch_10GHz.grim')])
case('two words', [*BODY, 'bolt hole.grim', 'Bolt_Holes.csv', 'inlet.grim'], [four('Bolt hole', 'bolt hole.grim'), ('Inlet', 'in place', 'inlet.grim')])
case('the plural of a line', [*BODY, 'joint.grim', 'joints.csv', 'latch.grim', 'latches.csv'], [('joints', '1 line', 'joint.grim'), four('Latch')])
# Nothing pairs these two lines. A window opens for the 2-D files, and GRIM asks about each CSV.
case('two lines in the plural', [*BODY, 'joint.grim', 'joints.csv', 'seam.grim', 'seams.csv'], None)
case('another name of the body', ['vehicle.grim', 'vehicle.stl', 'latch.grim', 'inlet.grim', 'latches.csv'], [four('Latch'), ('Inlet', 'in place', 'inlet.grim')], body='vehicle.grim')
case('a part that is named after the body', [*BODY, 'rocket_latch.grim', 'rocket_latches.csv', 'inlet.grim'], [four('Rocket latch', 'rocket_latch.grim'), ('Inlet', 'in place', 'inlet.grim')])
for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
print('wrong:', wrong)
sys.stdout.flush()
from probe_kit import leave
leave(0)
