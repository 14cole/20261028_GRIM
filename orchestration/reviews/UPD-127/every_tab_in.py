"""UPD-127: UPD-122/every_tab.py in one theme.   every_tab_in.py CHECKOUT OUT FOLDER "Windows Classic" """
import sys
from pathlib import Path

theme = sys.argv.pop(4)
script = Path(__file__).resolve().parents[1] / 'UPD-122' / 'every_tab.py'
source = script.read_text(encoding='utf-8')
assert source.count('\nw = p.window()\n') == 1
exec(compile(source.replace('\nw = p.window()\n', f'\nw = p.window()\nw._apply_application_palette({theme!r}, persist=False)\n'), str(script), 'exec'))
