"""Export with a stand-in for PowerPoint; another program saves the output file while the export runs."""
import sys, os, shutil, numpy as np, inspect
from pathlib import Path
from ppt_kit import *
from GRIM_Backend.reports import report as rp
folder = Path('export').resolve(); folder.mkdir(exist_ok=True)
spec = pd.build_azimuth_specs([('A', make(np.arange(0, 360., 10), f=[9.]))], frequencies=[9.], elevation=0., polarization='VV')
plan = rp.plan_azimuth_deck(spec) if hasattr(rp, 'plan_azimuth_deck') else None
if plan is None:
    names = [n for n in dir(rp) if 'plan' in n.lower()]; print(names)
    fn = next(getattr(rp, n) for n in names if n.startswith(('plan_', 'build_')) and 'image' not in n); print(fn, inspect.signature(fn))
    try: plan = fn(spec)
    except TypeError: plan = fn('t', spec)
class Writer:
    def __init__(self, other): self.other = other
    def write(self, plan, rendered, output_path, **_k):
        Path(output_path).write_bytes(b'GRIM report')
        self.other()
def case(name, before, during, overwrite):
    out = folder / f'{name.replace(" ", "_")}.pptx'
    if before is not None: out.write_bytes(before)
    def other():
        if during is not None: out.write_bytes(during)
    try: rp.export_powerpoint_report(plan, out, writer=Writer(other), **({'overwrite': overwrite} if 'overwrite' in inspect.signature(rp.export_powerpoint_report).parameters else {})); said = 'done'
    except Exception as e: said = f'{type(e).__name__}: {e}'
    print(f'{name:48s} -> {said[:150]} | file now: {out.read_bytes() if out.exists() else None}')
case('new file, nobody else', None, None, False)
case('new file, other program saves it meanwhile', None, b'work of another program', False)
case('confirmed replace, nobody else', b'old report', None, True)
case('confirmed replace, other program saves meanwhile', b'old report', b'work of another program', True)
print('left behind:', sorted(p.name for p in folder.iterdir() if p.name.startswith('.')))
os._exit(0)
