"""UPD-118: how long the 3-D view of the Assembly tab takes to draw while it is turned: draw_time.py TREE OUT (PYTHONPATH=orchestration/checks)"""
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
probe = HERE.parents[1] / 'checks' / 'probes' / 'probe_assembly.py'
text = probe.read_text(encoding='utf-8')


def part(begin, end):
    exec(compile(text[text.index(begin):text.index(end)], str(probe), 'exec'), globals())


part('"""', '# --- features placed from CSV files')
part('# --- the Assembly tab', "with p.step('a vehicle built in the tab')")
sys.path.insert(0, str(HERE.parent / 'UPD-093'))
from rocket import rocket

with p.step('draw'):
    window.resize(1280, 720)
    write_stl('rocket.stl', np.concatenate(list(rocket(1.).values())))
    panel.clear_all()
    settle()
    browse(panel.surface_picker, 'rocket.stl')
    choose(panel.surface_units, 'meters')
    settle()
    p.pump(lambda: panel._thread is None, timeout=20)
    canvas = space.scene_canvas
    took = []
    for round_ in range(3):
        for azim in range(-150, 150, 25):
            canvas.axes.view_init(24., float(azim))
            began = time.perf_counter()
            canvas.draw()
            took.append(time.perf_counter() - began)
    took = np.sort(np.array(took[2:])) * 1000
    print(f'{len(took)} pictures of {type(canvas).__name__}: median {np.median(took):.0f} ms, fastest {took[0]:.0f}, slowest {took[-1]:.0f}')
for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'], problem.get('trace', '')[-700:])
sys.stdout.flush()
from probe_kit import leave
leave(0)
