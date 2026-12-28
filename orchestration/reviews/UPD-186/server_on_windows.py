"""How long the Assembly tab holds still when the files of a vehicle are on a server that can't be reached: server_on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().with_name('on_windows.py')
exec(compile(pattern.read_text(encoding='utf-8').split("\nshow(*script('../UPD-123/rocket_files.py'")[0], str(pattern), 'exec'))
show(*script('../UPD-123/rocket_files.py', tree, files))
show(*script('../UPD-186/server_gone.py', tree, tempfile.mkdtemp(), files, extra=dict(AT_MOST='1500'), limit=1600))
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
