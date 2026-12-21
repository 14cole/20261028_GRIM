"""Additional stress. Hide lost modes on calibration rows, then require normal validation."""
from pathlib import Path
import json,sys
code=Path(__file__).with_name('multilist.py').read_text()
old='u[mask]*=1.+2.e-6'
assert code.count(old)==1
code=code.replace(old,'u[mask, max(1, (3*v.shape[0])//4):]=0.')
exec(compile(code,'trim_multilist','exec'),{'__name__':'__main__'})
