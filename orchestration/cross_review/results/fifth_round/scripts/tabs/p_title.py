"""Titles: line breaks, very long words, other alphabets; warnings and export with a stand-in for PowerPoint, and failures."""
import sys, os, inspect, numpy as np
from pathlib import Path
sys.path.insert(0, __import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),*'../../../../../cross_review/results/third_round/scripts'.split('/')))
from ppt_kit import make
from GRIM_Backend.reports import report as rp, plot_data as pd
specs = pd.build_azimuth_specs([('A', make(np.arange(0, 360., 10), f=[9.]))], frequencies=[9.], elevation=0., polarization='VV')
fns = [n for n in dir(rp) if n.startswith('plan_')]; print(fns)
import dataclasses
def plan_with(title):
    p = rp.plan_azimuth_slides(specs) if hasattr(rp, 'plan_azimuth_slides') else getattr(rp, fns[0])(specs)
    return dataclasses.replace(p, slides=tuple(dataclasses.replace(s, title=title) for s in p.slides))
box = rp.geometry_for_layout(plan_with('x').slides[0].layout).title; print('box %.0f x %.0f pt, size %s' % (box.width, box.height, rp.SLIDE_TITLE_FONT_SIZE_POINTS))
for name, title in (('normal', 'Azimuth cut at 9 GHz'), ('line break', 'First line\nSecond line'), ('CR and tab', 'A\rB\tC'), ('200 words', 'word '*200), ('one word of 150 letters', 'W'*150), ('one word of 400', 'i'*400), ('Chinese', '方位角 9 GHz 雷达散射截面'), ('Chinese long', '方'*150), ('Arabic', 'زاوية السمت'), ('emoji', '🚀 radar'), ('empty', ''), ('blank', '   '), ('60 percent signs', '%'*60), ('underscores name', 'body_with_a_long_file_name_'*8)):
    try:
        w = rp.slide_title_warnings(plan_with(title)); s, text = rp.fit_slide_title(title, box, rp.SLIDE_TITLE_FONT_SIZE_POINTS); print('%-26s size %5.1f lines %d warning %s' % (name, s, text.count('\n') + 1, w[0][:90] if w else '-'))
    except Exception as e: print('%-26s %s: %s' % (name, type(e).__name__, str(e)[:150]))
class Writer:
    def __init__(s, act): s.act = act
    def write(s, plan, rendered, output_path, **k): return s.act(Path(output_path))
folder = Path('tmp/export'); folder.mkdir(parents=True, exist_ok=True)
def run(name, act, **k):
    out = (folder/f'{name.replace(" ", "_")}.pptx').resolve(); notes = []
    try: rp.export_powerpoint_report(plan_with('t'), out, writer=Writer(act), notes=notes, **k); said = 'saved'
    except BaseException as e: said = '%s: %s' % (type(e).__name__, str(e)[:330])
    print('%-30s %s | notes %s | exists %s | left %s' % (name, said, notes, out.exists(), [p.name for p in folder.iterdir() if p.name != out.name]))
    for p in folder.iterdir(): p.unlink() if p.is_file() else None
run('all well', lambda p: p.write_bytes(b'x') and None); run('writer with a note', lambda p: (p.write_bytes(b'x'), ('Warning: title',))[1])
def fail(p): p.write_bytes(b'x'); raise RuntimeError('PowerPoint said no.')
run('writer fails', fail)
run('writer writes nothing', lambda p: None)
real = Path.unlink
def locked(self, missing_ok=False):
    if 'tmp/export' in str(self): raise PermissionError('in use')
    return real(self, missing_ok=missing_ok)
Path.unlink = locked
try:
    out = (folder/'locked.pptx').resolve()
    try: rp.export_powerpoint_report(plan_with('t'), out, writer=Writer(fail)); print('saved?')
    except BaseException as e: print('locked file: %s: %s' % (type(e).__name__, str(e)[:400]))
finally: Path.unlink = real
print('left', [p.name for p in folder.iterdir()]); [p.unlink() for p in folder.iterdir()]
