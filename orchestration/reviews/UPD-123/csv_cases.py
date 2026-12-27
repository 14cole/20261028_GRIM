"""UPD-123: CSVs of copies as people write them, through the window for a 3-D part and through "Read it again".

    PYTHONPATH=orchestration/checks python csv_cases.py CHECKOUT OUT
"""
import sys
import time
from pathlib import Path

probe = Path(__file__).resolve().parents[2] / 'checks' / 'probes' / 'probe_assembly.py'
source = probe.read_text(encoding='utf-8')
exec(compile(source[:source.index("with p.step('write the parts')")], str(probe), 'exec'))
exec(compile(source[source.index('# --- the Assembly tab'):source.index("with p.step('a vehicle built in the tab')")], str(probe), 'exec'))
body_file('body.grim'); point_file('ball.grim', 'ball'); seam_file('seam.grim'); write_stl('body.stl', deck_body())
csv = p.work / 'latch_copies.csv'
controls = lambda: panel.vehicle_feature_controls['point']
placed = lambda: [(part.label, part.placed, part.problem) for part in panel.vehicle_parts()[1:]]
SPOTS = ['1,1,3.937007874', '2,-3,3.937007874', '-3,-10,3.937007874']


def ids():
    return [row[0] for row in __import__('csv').reader(open(panel.model.values.point_locations_csv, newline=''))][1:]


def again(text, encoding='utf-8'):
    """Change the CSV as another program does, and press "Read it again"."""
    csv.write_bytes(text.encode(encoding))
    panel.show_part('point', 'latch')
    panel._update_workflow_readiness()
    shown = controls()['fix'].text(), controls()['notice'].text()
    controls()['fix'].click()
    settle()
    return *shown, panel.status_label.text()


with p.step('names'):
    start_vehicle()
    print('one name for all:', add_copies('latch', 'ball.grim', [f'bolt,{spot}' for spot in SPOTS], 'name,x,y,z'), ids())
    print('   again:', again('name,x,y,z\n' + ''.join(f'bolt,{spot}\n' for spot in SPOTS[:2])), placed(), ids())
    print('   again, in other letters:', again('name,x,y,z\n' + ''.join(f'{name},{spot}\n' for name, spot in zip(('Bolt', 'bolt', 'BOLT!'), SPOTS))), placed(), ids())
    print('   again, two names, two without:', again('name,x,y,z\n' + ''.join(f'{name},{spot}\n' for name, spot in zip(('latch 2', '', ''), SPOTS))), placed(), ids())

with p.step('forms of the file'):
    for name, text, encoding in (
            ('from Excel, with a mark at the start', '\ufeffX (in),Y (in),Z (in),Angle\r\n' + ''.join(f'{spot},45\r\n' for spot in SPOTS), 'utf-8'),
            ('tabs', 'x\ty\tz\n' + '\n'.join(spot.replace(',', '\t') for spot in SPOTS), 'utf-8'),
            ('empty lines and empty cells at the end', 'x,y,z,angle,,\n' + ''.join(f'{spot},,,\n,,,,,\n' for spot in SPOTS), 'utf-8'),
            ('a comment line first', '# latches\nx,y,z\n' + '\n'.join(SPOTS), 'utf-8'),
            ('a letter in a number', 'x,y,z\n' + '\n'.join(SPOTS) + '\n1,2,3.9in\n', 'utf-8'),
            ('NaN', 'x,y,z,angle\n' + SPOTS[0] + ',nan\n', 'utf-8'),
            ('an angle of 1e400', 'x,y,z,angle\n' + SPOTS[0] + ',1e400\n', 'utf-8'),
            ('the same point twice with other digits', 'x,y,z\n1,1,3.937007874\n1.0,1.00,3.937007874\n', 'utf-8'),
            ('two points almost at the same place', 'x,y,z\n1,1,3.937007874\n1.0000001,1,3.937007874\n', 'utf-8'),
            ('Windows-1252 with a letter outside ASCII', 'name,x,y,z\nlatch \u00b1,' + SPOTS[0] + '\n', 'cp1252'),
            ('UTF-16, as Excel saves "Unicode Text"', 'x,y,z\n' + '\n'.join(SPOTS), 'utf-16')):
        print(f'{name}:', again(text, encoding)[2], '|', placed())

with p.step('what does not fit'):
    for name, response, rows_, columns in (
            ('a 2-D response', 'seam.grim', SPOTS, 'x,y,z'), ('the body', 'body.grim', SPOTS, 'x,y,z'), ('no response', '', SPOTS, 'x,y,z'),
            ('a file that is not there', 'none.grim', SPOTS, 'x,y,z'), ('points far away', 'ball.grim', ['100,1,3.9'], 'x,y,z'),
            ('points in meters', 'ball.grim', [','.join(str(float(v) * INCH) for v in spot.split(',')) for spot in SPOTS], 'x,y,z'),
            ('a line column', 'ball.grim', [f'a,{spot}' for spot in SPOTS], 'line,x,y,z')):
        start_vehicle()
        print(f'{name}:', add_copies('latch', response, rows_, columns) if response else add_copies('latch', 'x', rows_, columns), '|', placed())

with p.step('many copies'):
    start_vehicle()
    rng = np.random.default_rng(4)
    many = np.column_stack([rng.uniform(-7.5, 7.5, 5000), rng.uniform(-19, 7, 5000), np.full(5000, 3.937007874)])
    began = time.time()
    print('5,000 copies:', add_copies('latch', 'ball.grim', [','.join(map(repr, row)) for row in many.tolist()], 'x,y,z'), placed(), round(time.time() - began, 1), 's until drawn')
    began = time.time(); panel.show_part('body'); panel.show_part('point', 'latch'); print('   its page:', round(time.time() - began, 2), 's')
    print('10,001 copies:', add_copies('latch', 'ball.grim', [','.join(map(repr, row)) for row in np.vstack([many, many + [0, .01, 0], many[:1]]).tolist()], 'x,y,z'), placed())

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-900:])
print('dialogs:', [str(each)[:200] for each in p.dialogs[-6:]])
sys.stdout.flush()
from probe_kit import leave
leave(0)
