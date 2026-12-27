"""UPD-123: a CSV of copies whose own names are not all different, read once more after a change.

    PYTHONPATH=orchestration/checks python same_names.py CHECKOUT OUT
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
exact = (HERE / 'copies.py').read_text(encoding='utf-8')
__file__ = str(HERE / 'copies.py')
exec(compile(exact[:exact.index('began = time.time()')], __file__, 'exec'))
from PySide6.QtWidgets import QPushButton

solved('latch.grim'), body_file('body.grim'), write_stl('body.stl', deck_body())
BODY = field('body.grim')
HEAD = 'name,x,y,z,angle'
spots = [((.05, -.12, .1), UP, 0.), ((-.1, -.3, .1), UP, 250.), ((.1, -.4, .1), UP, 90.), ((-.15, -.1, .1), UP, 45.)]


def table(names, places):
    return '\n'.join([HEAD, *(f'{name},{row}' for name, row in zip(names, rows(places)))]) + '\n'


for case, names in {'all alike': ['bolt'] * 4, 'some without a name': ['latch 2', '', '', ''], 'two alike': ['a', 'b', 'b', 'c'], 'like an automatic one': ['bolt', 'bolt', 'bolt_2', 'bolt'],
                    'none': [''] * 4, 'all different': list('abcd')}.items():
    part = 'part_' + case.replace(' ', '_')
    with p.step(case):
        start_vehicle()
        said = add_copies(part, 'latch.grim', table(names, spots[:3]).splitlines()[1:], HEAD)
        csv = p.work / f'{part}_copies.csv'
        right(f'{case}: added ({said})', build(f'{part}_one.grim') - BODY, truth(of(spots[:3]), behind_block))
        for step, places in {'the same again': spots[:3], 'one more point': spots, 'one fewer': spots[1:3], 'another order': spots[::-1]}.items():
            csv.write_text(table(names, places))
            panel.show_part('point', part); settle()
            edit = panel.vehicle_feature_controls['point']['csv']
            edit.set_path(str(csv)); edit.editing_finished.emit(); settle()
            text = panel.status_label.text()
            again = [button for button in panel.findChildren(QPushButton) if button.isVisible() and 'again' in button.text().lower()]
            if again:
                again[0].click(); settle()
                text += f' | after "{again[0].text()}": ' + panel.status_label.text()
            try:
                right(f'{case}, {step} ({text})'[:420], build(f'{part}_{step.replace(" ", "_")}.grim') - BODY, truth(of(places), behind_block))
            except Exception as error:
                print('WRONG', f'{case}, {step}: {type(error).__name__} {str(error)[-300:]} ({text})'[:700], flush=True)

for problem in p.problems:
    print('PROBLEM', problem['where'], problem['error'][:600], problem.get('trace', '')[-500:])
sys.stdout.flush()
from probe_kit import leave
leave(0)
