"""Run Offset through the window, including its dialog, then inspect ISAR and replay."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import time

import numpy as np
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QApplication, QInputDialog

from chains import RcsGrid, factor, load_dataset, save
from window import GrimCutWindow, select, settle


def peak(fig):
    ax = fig.axes[0]
    art = ax.images[0]
    if hasattr(art, 'native_values'):
        data = art.native_values
        j,i = np.unravel_index(np.nanargmax(data),data.shape)
        return art.native_x[i],art.native_y[j],float(data[j,i])
    data = np.ma.asarray(art.get_array()).filled(np.nan)
    j,i = np.unravel_index(np.nanargmax(data),data.shape)
    x0,x1,y0,y1 = art.get_extent()
    if art.origin=='upper':
        y0,y1 = y1,y0
    assert '(m)' in ax.get_xlabel()
    return (x0+(x1-x0)*(i+.5)/data.shape[1],
            y0+(y1-y0)*(j+.5)/data.shape[0],float(data[j,i]))


def run(app,folder,claim):
    w = GrimCutWindow(settings=QSettings(str(Path(folder)/'settings.ini'),QSettings.IniFormat))
    w.show()
    app.processEvents()
    a,f = np.linspace(-5.,5.,61),np.linspace(9,11,81)
    iq = factor(a,np.array([0.]),f*1.e9,[-.3,-.2,0.],-1)
    extra = {claim:'sqrt(sigma), exp(-jwt)' if claim=='amplitude_convention' else 'exp(-jwt)'}
    g = RcsGrid(a,[0.],f,['VV'],rcs=iq,extra=extra,
                units=dict(azimuth='deg',elevation='deg',frequency='GHz'))
    src = g.save(str(Path(folder)/'synthetic.grim'))
    w._publish_loaded_entry(dict(dataset=load_dataset(src),name='Point',path=src))
    w.table.selectRow(0)
    app.processEvents()

    def answer():
        dialog = app.activeModalWidget()
        assert isinstance(dialog,QInputDialog)
        dialog.setDoubleValue(6.)
        dialog.accept()
    QTimer.singleShot(30,answer)
    w.btn_offset.click()
    end = time.monotonic()+20
    while w.table.rowCount()!=2:
        app.processEvents()
        time.sleep(.01)
        assert time.monotonic()<end,w.status.currentMessage()
    assert '= offset_db(' in w.python_recorder.script
    w._activate_plot_tab('isar')
    w.combo_isar_units.setCurrentText('m')
    live = []
    for i in (0,1):
        w.table.selectRow(i)
        app.processEvents()
        select(w.list_pol,0)
        select(w.list_elev,0)
        select(w.list_freq,None)
        select(w.list_az,None)
        w.btn_isar_image.click()
        settle(app,w)
        live.append(peak(w.plot_figure))
    namespace = {'__file__':str(Path(folder)/'replay.py')}
    exec(compile(w.python_recorder.script,'window_replay','exec'),namespace)
    plots = re.findall(r'^(plot_\d+) = plot_datasets',w.python_recorder.script,re.M)
    assert len(plots)==2
    rows = []
    for i, plot in enumerate(plots):
        for route, (x,y,level) in [('window',live[i]),('replay',peak(namespace[plot]))]:
            rows.append(dict(declaration=claim,route=route,gain_dB=i*6,
                             expected_x_m=.2, expected_y_m=.3, actual_x_m=f'{x:.6f}',
                             actual_y_m=f'{y:.6f}', peak_dB=f'{level:.6f}'))
    w.hide()
    w.deleteLater()
    app.processEvents()
    return rows


if __name__ == '__main__':
    app = QApplication([])
    rows = []
    for claim in ('time_convention','amplitude_convention'):
        with TemporaryDirectory() as folder:
            rows.extend(run(app,folder,claim))
    save('window_focus.csv',rows)
