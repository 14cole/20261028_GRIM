"""Offscreen GUI timing checks. Run with GRIM root on PYTHONPATH."""
import logging, io, time, tempfile
import numpy as np
from PIL import Image
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
logging.getLogger('matplotlib.font_manager').setLevel(logging.ERROR)
app = QApplication([])
from GRIM_Backend.ui.app import GrimCutWindow
from GRIM_Backend.datasets.grid import RcsGrid
tmp = tempfile.TemporaryDirectory()
w = GrimCutWindow(settings=QSettings(tmp.name+'/settings.ini', QSettings.Format.IniFormat))
w.show()
app.processEvents()
p = w.ppt_workspace
p._show_error = lambda s: print('message',s)
# Expect a sharp peak at zero downrange, zero crossrange. Waterfall left/right
# plateaus differ by 6.0206 dB. Second grid has opposite step and 10x amplitude.
az, freq = np.linspace(-8,8,401), np.linspace(9,11,301)
field = np.broadcast_to(np.where(az[:,None]>0, 2., 1.)+0j, (len(az),len(freq)))
names = ['Lark','Finch']
for name, samples in zip(names,(field,field[::-1]*10)):
    w._add_dataset_row(RcsGrid(az,[0],freq,['VV'],rcs=samples[:,None,:,None],
                              units=dict(frequency='GHz',azimuth='deg',elevation='deg')),name,'synthetic')
def choose(row,key):
    w.main_tabs.setCurrentIndex(0)
    w._activate_plot_tab(key)
    w.table.selectRow(row)
    app.processEvents()
    for widget in (w.list_pol,w.list_elev,w.list_freq,w.list_az):
        widget.selectAll()
    app.processEvents()

def attempt(key,mode,stage):
    print(stage,mode,p._figure_source.choices())
    ok=p.add_figure_to_deck(key)
    assert bool(ok)==(stage!='early'), stage
    if ok:
        section=list(p._deck.values())[-1]
        plot=section.plan.slides[0].plots[0].plot
        im=np.asarray(Image.open(io.BytesIO(plot.image_png)).convert('RGB'))
        print(section.label,plot.title,[(n,ref() is w.active_dataset) for _,n,ref in section.sources],im.shape)
        tags=['Waterfall','Waterfall','Azimuth / Downrange','ISAR image','ISAR composite']
        assert plot.title.startswith(tags[i])
        assert tags[i] in section.plan.slides[0].title
        assert {n for _,n,_ in section.sources} == {names[row]} != {names[1-row]}
        assert all(ref() is w.active_dataset for _,_,ref in section.sources)
        if key=="plotting":
            assert names[row] in plot.title
        rgb=im.astype(int)
        red=(rgb[:,:,0] > 100) & (rgb[:,:,0] > 2*rgb[:,:,2]) & (rgb[:,:,1] < 90)
        if mode=='waterfall':
            left,right=(np.mean(red[300:540,c:c+120]) for c in [300,1080])
            assert (left-right)*(1 if row else -1) > .6
        else:
            yy,xx=np.where(red[:,750:1500])
            assert abs(np.median(yy)-580)<60 and abs(np.median(yy)-700)>60
            if key=='isar':
                assert abs(np.median(xx)+750-1150)<60
        ctx=w._plot_contexts[key]
        for ax in ctx.plot_figure.axes:
            for art in list(ax.images)+list(ax.collections):
                a=art.get_array()
                if a is not None and a.ndim>1:
                    print(type(art),a.shape, np.nanmin(a),np.nanmax(a),np.unravel_index(np.nanargmax(a),a.shape),ax.get_xlim(),ax.get_ylim())
                    if a.shape[1]>10:
                        if mode=='waterfall':
                            want=20*np.log10(np.abs((field[::-1]*10 if row else field).T))
                            assert np.allclose(a,want) and not np.allclose(a,want+.1)
                        elif key=='isar':
                            assert np.max(np.abs(np.unravel_index(np.nanargmax(a),a.shape)-np.array(a.shape)/2))<2
                        else:
                            assert abs(np.nanargmax(a)//a.shape[1]-a.shape[0]/2)<2
        if stage=='settled':
            assert plot.image_png == list(p._deck.values())[-2].plan.slides[0].plots[0].plot.image_png
        Image.fromarray(im).save(mode+names[row]+stage+'.png')
    return ok
for i,mode in enumerate(('waterfall','waterfall','az_vs_range','isar_image','isar_composite')):
    key='isar' if mode.startswith('isar') else 'plotting'
    row=i%2
    choose(row,key)
    getattr(w,'_plot_'+mode)()
    print('start',w.status.currentMessage())
    w.main_tabs.setCurrentWidget(p)
    attempt(key,mode,'early')
    deadline=time.monotonic()+30
    while getattr(w,'_ordinary_plot_pending',False) or getattr(w,'_isar_busy',False):
        app.processEvents()
        time.sleep(.01)
        assert time.monotonic()<deadline
    print('done',w.status.currentMessage())
    attempt(key,mode,'done')
    app.processEvents()
    attempt(key,mode,'settled')
