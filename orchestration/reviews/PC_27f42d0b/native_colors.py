"""Do the parts that Qt draws in Windows' own colors (scroll bars, the bars between panels) fit GRIM's themes, whatever Windows is set to?

    native_colors.py CHECKOUT            on GitHub's Windows machine: Windows set to light and to dark, GRIM as it is, with Qt's color scheme set to
                                         that of the theme ("scheme"), with style rules of its own ("sheet"), and with both

It changes the light or dark setting of Windows, so it refuses to run anywhere but on GitHub's machines (inner runs change nothing).
FIXES=none in the environment leaves out the tried corrections: for a version that has its own.
"""
import base64
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE, tree = Path(__file__).resolve().parent, Path(sys.argv[1]).resolve()
CHECKS = HERE.parents[1] / 'checks'
FIXES = os.environ.get('FIXES', 'none scheme sheet both').split()
SHEET = """
QSplitter::handle {{ background: {border}; }}
QScrollBar:vertical {{ background: {panel_bg}; width: 14px; margin: 0; border: none; }}
QScrollBar:horizontal {{ background: {panel_bg}; height: 14px; margin: 0; border: none; }}
QScrollBar::handle {{ background: {grid}; border-radius: 4px; margin: 2px; }}
QScrollBar::handle:vertical {{ min-height: 24px; }}
QScrollBar::handle:horizontal {{ min-width: 24px; }}
QScrollBar::handle:hover {{ background: {muted}; }}
QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
QTableCornerButton::section {{ background: {head_bg}; border: none; }}
"""


def blocks(picture, dark):
    """Blocks of one light color in a picture of a dark theme (of one dark color in a light theme): where, how large, which color. Texts and symbols are too thin to count."""
    import numpy as np
    from scipy import ndimage
    shine = picture[..., :3] @ (.299, .587, .114)
    odd = shine > .6 if dark else shine < .25
    found = []
    marks, count = ndimage.label(ndimage.binary_opening(odd, np.ones((3, 3))) if dark else ndimage.binary_opening(odd, np.ones((5, 5))))
    for number, (rows, columns) in enumerate(ndimage.find_objects(marks), 1):
        wide, high = columns.stop - columns.start, rows.stop - rows.start
        area = int((marks[rows, columns] == number).sum())
        if area > (250 if dark else 900) and area > .6 * wide * high:
            color = np.median(picture[rows, columns][marks[rows, columns] == number][:, :3], axis=0)
            found.append((columns.start, rows.start, wide, high, '#' + ''.join(f'{round(255 * c):02x}' for c in color)))
    return found


def inner(fix, folder):
    """One GRIM: every tab in every theme."""
    from probe_kit import Probe, leave
    p = Probe('native_colors', paths=())
    app = p.app()
    import numpy as np
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtGui import QPalette
    from PySide6.QtWidgets import QScrollBar, QSplitterHandle, QTabWidget
    from GRIM_Backend.datasets.grid import RcsGrid
    from GRIM_Backend.ui.palette import APPLICATION_PALETTES
    from matplotlib.image import imread
    f = np.linspace(8., 12., 81)
    RcsGrid(np.arange(0., 91.), [0.], f, ['HH', 'VV'], rcs=np.ones((91, 1, 81, 2), complex),
            units={'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'ghz', 'rcs_linear_quantity': 'sigma_3d', 'rcs_log_unit': 'dBsm', 'phase': 'rad'}).save(str(p.work / 'sample.grim'))
    w = p.window()
    w.resize(1400, 860)
    w._handle_files_dropped([str(p.work / 'sample.grim')])

    def settle(seconds=.35):
        end = time.time() + seconds
        while time.time() < end:
            app.processEvents()
            time.sleep(.005)

    settle(2.)
    print(f'   style {app.style().objectName()}, color scheme {app.styleHints().colorScheme().name}, window color of the palette {app.palette().color(QPalette.Window).name()}', flush=True)
    tabs = max(w.findChildren(QTabWidget), key=lambda t: t.width() * t.height())
    for theme, colors in APPLICATION_PALETTES.items():
        if fix in ('scheme', 'both'):
            app.styleHints().setColorScheme(Qt.ColorScheme.Dark if colors['is_dark'] else Qt.ColorScheme.Light)
        w._apply_application_palette(theme, persist=False)
        if fix in ('sheet', 'both') and colors['is_dark']:
            w.setStyleSheet(w.styleSheet() + SHEET.format(**{k: v for k, v in colors.items() if isinstance(v, str)}))
        found, spots = {'bars between panels': [], 'scroll bars': []}, []
        for k in range(tabs.count()):
            tabs.setCurrentIndex(k)
            settle()
            picture = w.grab().toImage()
            ratio = picture.devicePixelRatio()
            for kind, name in ((QSplitterHandle, 'bars between panels'), (QScrollBar, 'scroll bars')):
                for part in w.findChildren(kind):
                    if not part.isVisible() or part.visibleRegion().isEmpty() or min(part.width(), part.height()) < 2:
                        continue
                    if isinstance(part, QScrollBar) and part.maximum() <= part.minimum():
                        continue
                    at, bright = part.mapTo(w, QPoint(0, 0)), []
                    for x in np.linspace(1, part.width() - 2, 7):
                        for y in np.linspace(1, part.height() - 2, 41):
                            c = picture.pixelColor(int((at.x() + x) * ratio), int((at.y() + y) * ratio))
                            bright.append(.299 * c.redF() + .587 * c.greenF() + .114 * c.blueF())
                    found[name].append((tabs.tabText(k), float(np.mean(bright))))
            file = folder / f'{theme} {k} {tabs.tabText(k).strip("*")}.png'
            picture.save(str(file))
            spots += [(tabs.tabText(k).strip('*'), *spot) for spot in blocks(imread(file), colors['is_dark'])]
        dark = colors['is_dark']
        for name, parts in found.items():
            odd = [f'{tab} {value:.2f}' for tab, value in parts if (value > .45) == bool(dark)]
            print(f'   {theme}, {name}: {len(parts)} seen, brightness {min((v for _, v in parts), default=0):.2f} to {max((v for _, v in parts), default=0):.2f}'
                  + (f'; {len(odd)} {"bright on the dark" if dark else "dark on the light"} theme: ' + ', '.join(odd[:8]) if odd else ''), flush=True)
        if spots:
            print(f'   {theme}, {"bright" if dark else "dark"} blocks: ' + '; '.join(f'{tab} {wide} x {high} at {x}, {y} {color}' for tab, x, y, wide, high, color in spots[:16]), flush=True)
    for problem in p.problems:
        print('   PROBLEM', problem['where'], problem['error'][:300])
    leave(0)


def picture(path):
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice
    from PySide6.QtGui import QImage
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.WriteOnly)
    QImage(str(path)).save(buffer, 'JPG', 80)
    text = base64.b64encode(bytes(data)).decode()
    print('PICTURE', f'{path.parent.name}_{path.stem}.jpg'.replace(' ', '_'))
    print('\n'.join('B64 ' + text[i:i + 2000] for i in range(0, len(text), 2000)), flush=True)


if len(sys.argv) > 3:                       # native_colors.py CHECKOUT OUT inner FIX FOLDER
    inner(sys.argv[4], Path(sys.argv[5]))
if os.name == 'nt' and os.environ.get('GITHUB_ACTIONS') != 'true':
    sys.exit('This changes the light or dark setting of Windows. It only runs on the machines of GitHub.')
work = Path(tempfile.mkdtemp())
for system in ('light', 'dark') if os.name == 'nt' else ('this machine',):
    if os.name == 'nt':
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r'Software\Microsoft\Windows\CurrentVersion\Themes\Personalize') as key:
            for name in ('AppsUseLightTheme', 'SystemUsesLightTheme'):
                winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, int(system == 'light'))
    for fix in FIXES:
        folder = work / f'{system}_{fix}'.replace(' ', '_')
        folder.mkdir()
        began = time.monotonic()
        done = subprocess.run([sys.executable, '-W', 'ignore', __file__, str(tree), str(work / 'out'), 'inner', fix, str(folder)], cwd=tempfile.mkdtemp(), timeout=300, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                              env=dict(os.environ, PYTHONIOENCODING='utf-8', QT_QPA_PLATFORM='windows' if os.name == 'nt' else 'offscreen', PYTHONPATH=os.pathsep.join(map(str, (CHECKS, tree, tree / 'tools/GHOST')))),
                              text=True, encoding='utf-8', errors='replace')
        print(f'=== Windows set to {system}, correction: {fix} ({time.monotonic() - began:.0f} s, ended with {done.returncode})')
        print('\n'.join(line[:400] for line in done.stdout.splitlines() if line.strip() and 'propagateSizeHints' not in line and 'plugin does not support' not in line), flush=True)
import numpy as np
from matplotlib.image import imread
print('=== The same look with Windows light and dark?')
for fix in FIXES if os.name == 'nt' else ():
    for theme in ('Dark', 'Neutral Dark', 'Colorful', 'Windows Classic'):
        apart = []
        for one in sorted((work / f'light_{fix}').glob(f'{theme} ?*.png')):
            if one.stem[len(theme) + 1:len(theme) + 2].isdigit():
                a, b = imread(one), imread(work / f'dark_{fix}' / one.name)
                apart.append((one.stem[len(theme) + 3:], int((np.abs(a - b).max(axis=-1) > .02).sum()) if a.shape == b.shape else -1))
        print(f'   {fix}, {theme}: ' + ', '.join(f'{tab} {dots}' for tab, dots in apart), 'dots differ')
for name, wanted in (('light_none', ('Dark 1', 'Dark 2')), ('light_both', ('Dark 0', 'Dark 1', 'Dark 2', 'Dark 5')), ('dark_none', ('Dark 2', 'Windows Classic 1', 'Windows Classic 2')), ('dark_both', ('Windows Classic 2',))) if os.name == 'nt' else ():
    for path in [path for each in wanted for path in (work / name).glob(f'{each} *.png')]:
        picture(path)
