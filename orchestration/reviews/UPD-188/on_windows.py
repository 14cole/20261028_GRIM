"""hover_tables.py with Windows in light and in dark mode, with pictures in the log: on_windows.py CHECKOUT"""
from pathlib import Path

base = Path(__file__).resolve().parent.parent / 'PC_cc7573ce/on_windows.py'
text = base.read_text(encoding='utf-8')
assert text.count("'hover_cells.py'") == 1
exec(compile(text.replace("'hover_cells.py'", "'hover_tables.py'"), __file__, 'exec'))
