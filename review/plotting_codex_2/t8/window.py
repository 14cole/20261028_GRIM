"""Qt offscreen, capture plotted numeric evidence and execute the actual recorder."""
import logging
from pathlib import Path
import re
import time
from tempfile import TemporaryDirectory

import numpy as np
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings

from chains import (UP, RcsGrid, load_dataset, save, write)
from GRIM_Backend.ui.app import GrimCutWindow

logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
MODES = ['azimuth_rect','azimuth_polar','frequency','elevation_sweep','waterfall',
         'cdf','sector_stats','range_freq','az_vs_range','isar_image',
         'isar_composite','compare','delta_map']
ISAR = ('az_vs_range','isar_image','isar_composite')


def select(p,i):
    p.clearSelection()
    if i is None:
        p.selectAll()
    else:
        p.item(i).setSelected(True)


def settle(app,window):
    deadline = time.monotonic()+20.
    start = time.monotonic()
    while time.monotonic()<deadline:
        app.processEvents()
        if (time.monotonic()-start>.12 and window._plot_is_drawn()
                and not getattr(window,'_ordinary_plot_pending',False)):
            return
        time.sleep(.005)
    raise RuntimeError(window.status.currentMessage())


def read(fig, key, *, debug=False):
    ax = fig.axes[0]
    if key in ('azimuth_rect','azimuth_polar','frequency','elevation_sweep','phase'):
        return np.asarray(ax.lines[0].get_ydata(), float)
    if key=='cdf':
        line = ax.lines[0]
        return np.asarray(line.get_xdata()[1:-1], float)
    if key=='sector_stats':
        return np.asarray(ax.lines[0].get_ydata()[:1],float)
    if key=='compare':
        return np.asarray(fig.axes[1].lines[1].get_ydata(),float)
    artist = ax.images[0] if ax.images else ax.collections[0]
    plane = np.ma.asarray(artist.get_array()).filled(np.nan)
    if debug:
        print(key, plane.shape, np.nanmin(plane), np.nanmax(plane))
    if key in ('waterfall','delta_map'):
        return plane
    if key in ('az_vs_range','range_freq'):
        return np.nanmax(plane,axis=0)
    return np.array([np.nanmax(plane)])


def truth(db):
    def peak(cut):
        return 20*np.log10(np.average(10**(cut/20),weights=np.hanning(cut.shape[-1]),axis=-1))
    plane = db[:,1,:]
    return dict(azimuth_rect=plane[:,10],azimuth_polar=plane[:,10],frequency=plane[8],
                elevation_sweep=db[8,:,10],waterfall=plane.T,cdf=np.sort(plane[:,10]),
                sector_stats=np.array([10*np.log10((10**(plane/10)).mean())]),
                range_freq=peak(np.lib.stride_tricks.sliding_window_view(plane[8],8)),
                az_vs_range=peak(plane),isar_image=np.array([peak(peak(plane))]),
                isar_composite=np.array([peak(peak(plane))]),
                compare=np.full(len(plane),-5.),delta_map=np.full(plane.T.shape,-5.))


def run(app,folder,fmt,sign,rad):
    settings = QSettings(str(Path(folder)/'settings.ini'),QSettings.IniFormat)
    settings.clear()
    w = GrimCutWindow(settings=settings)
    w.show()
    app.processEvents()
    a,e,f = np.linspace(-4,4,17),np.array([-1.,0.,1.]),np.linspace(9,11,21)
    db = a[:,None,None]*.25 + e[None,:,None]+(f[None,None,:]-10)*.5
    expected = truth(db)
    expected['phase'] = np.full(len(a),sign*90.)
    z = 10**(db[...,None]/20)*(1j*sign)
    units = dict(azimuth='rad' if rad else 'deg',elevation='deg',frequency='MHz' if rad else 'GHz')
    extra = dict(time_convention='exp(+jwt)' if sign==1 else 'exp(-jwt)',polarization_basis=UP)
    def publish(name,gain):
        g = RcsGrid(np.deg2rad(a) if rad else a,e,f*(1000 if rad else 1),['VV'],
                    rcs=z*10**(gain/20),units=units,extra=extra)
        path = Path(folder)/name
        path.mkdir()
        src = write(g,path,fmt,np.random.default_rng(8))
        w._publish_loaded_entry(dict(dataset=load_dataset(src),name=name,path=src))

    publish('A',0.)
    w.table.selectRow(0)
    app.processEvents()
    w.analysis_controls.set_sector_settings(boxes=[
        dict(name='All', azimuth_band=(-4.,4.), frequency_band=(9.e9,11.e9))])
    captured = []
    for mode in ['phase']+MODES:
        key = 'azimuth_rect' if mode=='phase' else mode
        print(fmt, sign, rad, mode,flush=True)
        tab = 'isar' if key in ISAR else 'plotting'
        w._activate_plot_tab(tab)
        controls = w._plot_controls_by_tab[tab]
        if key=='compare':
            publish('B',5.)
            w.table.selectAll()
            app.processEvents()
        if 'phase' in controls:
            controls['phase'].setChecked(mode=='phase')
        select(w.list_pol,0)
        select(w.list_az,8 if key in ['frequency','elevation_sweep','range_freq'] else None)
        select(w.list_freq,10 if key in ['azimuth_rect','azimuth_polar','elevation_sweep','cdf','compare'] else None)
        select(w.list_elev,None if key=='elevation_sweep' else 1)
        previous = w.python_recorder.script
        if key in controls:
            controls[key].click()
        else:
            w._render_plot_mode(key)
            w._on_explicit_plot_clicked(key)
        settle(app,w)
        assert w.last_plot_mode == key, w.status.currentMessage()
        tail = w.python_recorder.script[len(previous):]
        plots = re.findall(r'^(plot_\d+) = plot_datasets',tail,re.M)
        live = read(w.plot_figure,mode,debug=True)
        print(w.status.currentMessage()[:50],plots,'got',live.shape,'expected',expected[mode].shape)
        captured.append((mode,live.copy(),plots))
    namespace = {'__file__':str(Path(folder)/'recorded.py')}
    exec(compile(w.python_recorder.script,'window_replay','exec'),namespace)
    rows = []
    samples = []
    for mode,live,plots in captured:
        ref = expected[mode]
        replay = read(namespace[plots[0]],mode,debug=True) if plots else None
        assert live.shape == ref.shape and np.isfinite(live).all()
        if replay is not None:
            assert replay.shape == ref.shape and np.isfinite(replay).all()
        def fmt_err(a,b):
            return '' if a is None else f'{abs(a-b).max():.7g}'
        rows.append(dict(fmt=fmt,sign=sign,angular_unit=units['azimuth'],mode=mode,
                         cells=live.size,unit='deg' if mode=='phase' else 'dB',
                         window_vs_truth=fmt_err(live,ref),replay_vs_truth=fmt_err(replay,ref),
                         replay_vs_window=fmt_err(replay,live)))
        for index, value in np.ndenumerate(live):
            samples.append(dict(fmt=fmt,sign=sign,mode=mode,index=' '.join(map(str,index)),
                                truth=f'{ref[index]:.7g}',window=f'{value:.7g}',
                                replay='' if replay is None else f'{replay[index]:.7g}'))
    w.hide()
    w.deleteLater()
    app.processEvents()
    return rows,samples


if __name__=='__main__':
    app = QApplication([])
    results = []
    looks = []
    for fmt,sign,rad in [('grim',1,False), ('csv',-1,True)]:
        with TemporaryDirectory() as folder:
            rows,samples = run(app,folder,fmt,sign,rad)
            results.extend(rows)
            looks.extend(samples)
    save('window.csv',results)
    save('window_looks.csv',looks)
