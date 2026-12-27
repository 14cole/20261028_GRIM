"""UPD-149, 150 and 152: a held cut of a rocket, and the slider that moves over it. The plot after the last step is saved as a picture.

    WORK=EMPTY_FOLDER PYTHONPATH=orchestration/checks:CHECKOUT:CHECKOUT/tools/GHOST python pictures.py ROCKET.grim PICTURE.png
"""
import sys
from pathlib import Path

helpers = Path(__file__).resolve().parents[1] / 'UPD-024_to_028' / 'window.py'
exec(compile(helpers.read_text(encoding='utf-8'), str(helpers), 'exec'))
window = open_window(1180, 760)
add(window, RcsGrid.load(sys.argv[1]), 'rocket')
settle(window)
choose_rows(window, 0)
names = [window.list_pol.item(row).text() for row in range(window.list_pol.count())]
pick(window.list_pol, [names.index('VV')]), pick(window.list_freq, [0]), pick(window.list_elev, [0])
window.list_az.selectAll()
settle(window)
button(window, 'azimuth_rect').click()
settle(window)
button(window, 'hold').setChecked(True)
button(window, 'slider').click()
settle(window)
bar = window.plot_slider
bar.combo_axis.setCurrentIndex(bar.combo_axis.findData('elevation'))
settle(window)
for row in 1, 0, 2:
    bar.slider.setValue(row)
    settle(window)
    print(bar.value_label.text(), [line.get_label() for line in window.plot_ax.lines if not line.get_label().startswith('_')])
window.plot_canvas.grab().save(sys.argv[2])
window._confirm_python_script_close = lambda *_: True
from probe_kit import leave
leave(0)
