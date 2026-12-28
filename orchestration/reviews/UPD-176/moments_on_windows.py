"""UPD-176 on Windows: responses that are saved again while a check or a build runs, at different moments. moments_on_windows.py CHECKOUT"""
from pathlib import Path

pattern = Path(__file__).resolve().parent / 'on_windows.py'
exec(compile(pattern.read_text(encoding='utf-8').split("\nshow(*script('../UPD-123/rocket_files.py'")[0], str(pattern), 'exec'))


def moments(later):
    return given('../UPD-176/solved_again.py', 'moments', extra=dict(LATER=later, PYTHONPATH=os.pathsep.join(map(str, folders))))


show(*script('../UPD-123/rocket_files.py', tree, files))
with ThreadPoolExecutor(3) as together:
    for name, ended, seconds, lines in together.map(moments, ('0', '0', '0', '.003', '.012', '.027')):
        show(name, ended, seconds, lines)
        print('\n'.join(line[:700] for line in lines if 'an error in the console' in line or '; words [' in line))
print(f'ALL IN {time.monotonic() - started:.0f} s: {counts[0]} right, {counts[1]} wrong', flush=True)
