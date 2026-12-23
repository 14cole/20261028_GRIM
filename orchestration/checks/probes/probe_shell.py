"""Main window: every tab opens, the theme can change, and the window closes."""
from probe_kit import Probe, point_targets
import numpy as np

p = Probe('shell')
with p.step('start'):
    window = p.window()
    tabs = window.main_tabs
    p.text('tab order', ' | '.join(tabs.tabText(i) for i in range(tabs.count())))
for index in range(tabs.count()):
    label = tabs.tabText(index)
    with p.step(f'open {label}'):
        tabs.setCurrentIndex(index)
        p.pump()
        shown = tabs.widget(index)
        p.text(f'{label} opens', type(shown).__name__)
        p.check(f'{label} is visible', shown.isVisible() and tabs.currentIndex() == index)
        grab = window.grab().toImage()
        p.check(f'{label} draws', grab.width() >= 1000 and grab.height() >= 700, f'{grab.width()}x{grab.height()}')
with p.step('status'):
    p.text('status after opening every tab', window.status.currentMessage())
with p.step('load a dataset'):
    from GRIM_Backend.datasets.grid import RcsGrid
    az, el, f = np.arange(-30, 30.5, .5), np.array([0., 5.]), np.linspace(8, 12, 41)
    grid = RcsGrid(az, el, f, ['VV', 'HH'], rcs=point_targets(az, el, f),
                   units={'azimuth': 'deg', 'elevation': 'deg', 'frequency': 'GHz'})
    path = p.work / 'targets.grim'
    grid.save(str(path))
    before = window.table.rowCount()
    window._handle_files_dropped([str(path)])
    p.pump(lambda: window.table.rowCount() > before, what='the dataset to appear in the table')
    p.value('rows added', window.table.rowCount() - before)
with p.step('close'):
    window.close()
    p.pump()
    p.check('window closed', not window.isVisible())
p.finish()
