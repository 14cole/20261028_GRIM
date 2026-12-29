"""When is a kept result of GHOST's Solver page stale? ghost_stale.py CHECKOUT OUT
The mark must follow what the solved file holds now: good while it holds the solved drawing, stale once it holds another one."""
import os, sys, shutil
from pathlib import Path
R = Path(__file__).resolve().parents[4] / 'reviews'; source = R / 'UPD-166' / 'pages.py'
text = source.read_text(encoding='utf-8').replace('Path(__file__)', f'Path({str(source)!r})')
exec(compile(text.split('\nstart()\nALL = ')[0], str(source), 'exec'))
from PySide6.QtWidgets import QFileDialog
answers = []; QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (answers.pop(0), ''))
work = Path('.').resolve() / 'ghost_stale'; shutil.rmtree(work, ignore_errors=True); work.mkdir(); bad = 0
start((1400, 900)); one, two = geo('one', ring()), geo('two', ring(radius=.08)); first, other = one.read_bytes(), two.read_bytes()
def look(what, stale):
    global bad; pause(.2); got = 'Stale' in page.btn_export.text(); bad += got != stale
    print(('right ' if got == stale else 'WRONG ') + f'{what}: {"stale" if got else "good"}, export {"on" if page.btn_export.isEnabled() else "off"}', flush=True)
def fresh():
    one.write_bytes(first); two.write_bytes(other); editor.open_file(str(one)); pause(.2); assert solve(output=work / 'one.grim'), 'not solved'; look('solved', False)
fresh(); editor.open_file(str(two)); look('another file open', False); editor.open_file(str(one)); look('back at the solved file, unchanged', False)
answers.append(str(work / 'copy.geo')); editor.save_geo(); look('the same drawing saved under another name', False); editor.open_file(str(one)); look('and back again', False)
editor.open_file(str(two)); one.write_bytes(other); look('another program wrote another drawing into the solved file (not opened yet)', False); editor.open_file(str(one)); look('that file opened', True)
fresh(); editor.open_file(str(two)); answers.append(str(one)); editor.save_geo(); look('another drawing saved over the solved file', True)
one.write_bytes(first); editor.open_file(str(one)); look('the solved drawing put back by another program and opened (stays stale: careful)', True)
fresh(); editor.open_file(str(two)); one.unlink(); editor.open_file(str(two)); look('the solved file is gone, another one open', False)
fresh(); editor.open_file(str(two)); editor.open_file(str(one)); table = getattr(editor, 'segment_table', None)
names = [n for n in dir(editor) if 'dirty' in n.lower()]; print('names', names)
for n in ('mark_dirty', '_mark_dirty', 'set_dirty', '_set_dirty'):
    if hasattr(editor, n):
        try: getattr(editor, n)()
        except TypeError: getattr(editor, n)(True)
        look(f'edited after coming back ({n})', True); break
print('=== WRONG', bad); print('told', [str(d)[:160] for d in told[-4:]]); sys.stdout.flush(); os._exit(0)
