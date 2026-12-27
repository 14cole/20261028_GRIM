"""The bars between panels and the scroll bars of UPD-126 on Windows, set to light and to dark: bars.py CHECKOUT (only on GitHub's machines)"""
import os
import runpy
from pathlib import Path

os.environ['FIXES'] = 'none'
runpy.run_path(str(Path(__file__).resolve().parents[1] / 'PC_27f42d0b/native_colors.py'), run_name='__main__')
