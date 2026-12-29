"""in_window.py CHECKOUT OUT FILES: two lines that share a stretch, in Assembly's window: what stands there before a build, what a build says, and whether it builds once one of them is shortened, left out or Mirror is unchecked.

    PYTHONPATH=orchestration/checks python in_window.py CHECKOUT OUT FILES        FILES: the folder with the rocket"""
import sys
from pathlib import Path
HERE_R = Path(__file__).resolve().parents[1]; out_r = Path(sys.argv[2]).resolve(); sys.argv[4:] = ['none']
__file__ = str(HERE_R / 'UPD-186' / 'vehicle_files.py')
exec(compile(Path(__file__).read_text(encoding='utf-8').split('\nBox_186.question, ')[0], __file__, 'exec'), globals())
Box_186.question, Box_186.warning = answer_186('question'), answer_186('warning')
place = example_vehicle('overlap'); print('    built', build_186()); out_r.mkdir(parents=True, exist_ok=True)
def lines_of(text): (place / 'seam.csv').write_text('line,x,y,z\n' + text, encoding='utf-8'); settle(); from PySide6.QtCore import QEvent as E; panel.event(E(E.Type.WindowActivate)); settle(); wait_160(); panel.use_points('line', 'seam', str(place / 'seam.csv')); settle(); wait_160()
def state(label):
    settle(); wait_160(); table = panel.problem_table; shown = [' | '.join(table.item(r, c).text() for c in range(table.columnCount()) if table.item(r, c)) for r in range(table.rowCount())] if table.isVisibleTo(window) else []
    print(f'  {label}: bar {told_186()["bar"][:170]!r}; button {panel.build_button.isEnabled()}; problems {shown[:3]}'); sys.stdout.flush()
def build(label):
    before = len(p.dialogs); ok = build_186(); settle(); wait_160(); print(f'  {label}: built {ok}; bar {told_186()["bar"][:260]!r}; status {panel.status_label.text()[:260]!r}; {[d[:300] for d in p.dialogs[before:]]}'); sys.stdout.flush()
right = 'right,3,-10,0\nright,3,0,0\n'
lines_of(right + 'right front,3,-1,0\nright front,3,9.4,0\n'); state('1 in shared'); window.grab().save(str(out_r / 'shared.png')); build('   Build'); window.grab().save(str(out_r / 'refused.png'))
lines_of(right + 'right front,3,0,0\nright front,3,9.4,0\n'); state('meeting at the end'); build('   Build')
lines_of(right + 'left,-3,-10,0\nleft,-3,0,0\n'); state('one on each side'); build('   Build'); names = [each for kind, each in ((x.kind, x.name) for x in panel.vehicle_parts()) if kind == 'line'] if hasattr(panel.vehicle_parts()[0], 'kind') else []
seam = names[0] if names else 'seam'; panel.show_part('line', seam); panel._change_part_settings('line', mirror='x'); state('the same with Mirror'); build('   Build')
lines_of(right + 'left,-3,-1,0\nleft,-3,9.4,0\n'); state('Mirror, 1 in shared'); build('   Build'); panel._change_part_settings('line', mirror=False); state('Mirror unchecked'); build('   Build')
for each in p.problems[:5]: print('PROBLEM', each['error'][:300])
panel._recipe_dirty = False; from probe_kit import leave as leave_r; leave_r(0)
