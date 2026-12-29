"""My repeat of finding 3 of the Codex review of GHOST: solve box.geo, open another drawing, save that one as box.geo, export the last result."""
import os, sys
from pathlib import Path
R = Path(__file__).resolve().parents[4] / 'reviews'; source = R / 'UPD-166' / 'pages.py'
text = source.read_text(encoding='utf-8').replace('Path(__file__)', f'Path({str(source)!r})')
exec(compile(text.split('\nstart()\nALL = ')[0], str(source), 'exec'))
from PySide6.QtWidgets import QFileDialog
answers = []; QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (answers.pop(0), ''))
work = Path('.').resolve() / 'ghost_work'; work.mkdir(exist_ok=True)
start((1400, 900)); one, two = geo('one', ring()), geo('two', ring(radius=.08))
editor.open_file(str(one)); pause(.2); print('solved', solve(output=work / 'one.grim'), '| button:', page.btn_export.text(), page.btn_export.isEnabled())
editor.open_file(str(two)); pause(.2); print('another drawing open: button', page.btn_export.text(), page.btn_export.isEnabled())
answers.append(str(one)); editor.save_geo(); pause(.3); print('saved over the first:', Path(editor.loaded_path).name, '| button', page.btn_export.text(), page.btn_export.isEnabled(), '| status', page.lbl_status.text()[:120])
print('told', [str(d)[:200] for d in told[-3:]])
answers.append(str(work / 'export.grim')); page.btn_export.click(); pause(.5); print('exported file there:', (work / 'export.grim').exists(), '| status', page.lbl_status.text()[:160])
sys.stdout.flush(); os._exit(0)
