"""Pictures of the places that UPD-190 to 193 change, in two themes: looks.py CHECKOUT OUT.   Started like the scripts of the second review round (run.sh)."""
import sys, time
from pathlib import Path
from win import *
from PySide6.QtWidgets import QApplication
from GRIM_Backend.ui.dataset_dialogs import TimeGateDialog
from GRIM_Backend.ui.image_comparison import open_image_comparison

OUT = Path(sys.argv[2]).resolve(); OUT.mkdir(parents=True, exist_ok=True)
tabs = W.main_tabs
def show(label): tabs.setCurrentIndex([tabs.tabText(i) for i in range(tabs.count())].index(label)); p.pump()
def rest(seconds):
    end = time.monotonic() + seconds
    while time.monotonic() < end: QApplication.processEvents(); time.sleep(.01)
def picture(widget, name): rest(.4); widget.grab().save(str(OUT / f'{name}.png')); print('picture', name, widget.width(), widget.height(), flush=True)

load(FILES / 'vehicle.grim'); show('Plotting')
gui = None
for theme in ('Dark', 'Windows Classic'):
    short = theme.split()[-1].lower()
    W._apply_application_palette(theme, persist=False); W.resize(1400, 900); rest(.3)
    dataset = W.table.item(0, 0).data(Qt.UserRole)
    dialog = TimeGateDialog(dataset, parent=W); dialog.show(); p.pump(lambda: dialog._axes.lines, 30, 'the preview'); picture(dialog, f'time_gate_{short}'); dialog.close()
    pick(0); W._plot_controls_by_tab['plotting']['waterfall'].click(); wait(); rest(.5)
    images = open_image_comparison(W); images.capture('a'); rest(.5); images.capture('b'); p.pump(lambda: len(images.figure.axes) == 7, 30, 'images A and B'); picture(images, f'images_{short}'); images.close(); rest(.2)
    show('PPT'); ppt = W.ppt_workspace; ppt.add_figure_to_deck('plotting'); rest(.3); picture(W, f'deck_{short}'); show('Plotting')
    show('FREDDY'); gui = W.freddy_integration.workspace; ui = sys.modules[type(gui).__module__]
    layer = ui.LayerConfig(.1, False, '', '', 0., material_source='constant', constant_eps_real=4., constant_eps_imag=-1.2)
    gui.layers = [layer]; gui._refresh_layers(); gui._select_mode(gui._mode_labels.index('Impedance')); gui.f_start_var.set('6'); gui.f_stop_var.set('10'); gui.f_step_var.set('0.25')
    gui._compute_impedance(); p.pump(lambda: not gui.job_is_running(), 60, 'FREDDY'); picture(W, f'freddy_{short}')
    layer.thickness_in = .215; gui._refresh_layers(); rest(.2)
    W.resize(1024, 700); picture(W, f'freddy_changed_{short}')
    print('line:', repr(gui.analysis_panels['Impedance'].notice.text())); W.resize(1400, 900); show('Plotting')
done()
