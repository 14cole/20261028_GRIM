"""material_tables.py in GRIM and in FREDDY's own window, with Windows in light and in dark mode, with pictures in the log: on_windows.py CHECKOUT"""
from pathlib import Path

base = Path(__file__).resolve().parent.parent / 'PC_cc7573ce/on_windows.py'
text = base.read_text(encoding='utf-8')
for old, new in (("'hover_cells.py'", "'material_tables.py'"), ("for mode in ('light', 'dark'):          # of Windows itself\n", "for mode, more in (('light', []), ('light', ['alone']), ('dark', []), ('dark', ['alone'])):\n"),
                 ("*sys.argv[2:]]", "*more]"), ("=== Windows in {mode} mode:", "=== Windows in {mode} mode {more}:")):
    assert text.count(old) == 1, old
    text = text.replace(old, new)
exec(compile(text, __file__, 'exec'))
