"""Image-change stress control. Validate every bright native pixel by direct summation."""
from soak import *

def check_plot(s):
    mesh, = w._isar_meshes
    x,y = np.meshgrid(mesh.native_x,mesh.native_y)
    measured = np.asarray(mesh.native_values)
    assert measured.shape==x.shape
    t = np.radians(a[:,None])
    k = 4*np.pi*f/299792458.
    weights = np.hanning(len(a))[:,None]*np.hanning(len(f))
    # Supported region of this uniform sweep, with no missing cells.
    u = np.broadcast_to(x.ravel()[:,None],(x.size,len(a)))
    v = y.ravel()[:,None]
    q = np.maximum(abs(u*np.cos(t.T)-v*np.sin(t.T))*4*f.max()*np.radians(.5),
                   abs(u*np.sin(t.T)+v*np.cos(t.T))*4*(f[1]-f[0]))/299792458.
    ok = q.max(axis=1).reshape(x.shape)<1-1e-7
    holes = np.sum(ok&~np.isfinite(measured))
    error = []
    for i in range(0,x.size,256):
        sl = slice(i,i+256)
        phase = x.ravel()[sl,None,None]*k*np.sin(t)+y.ravel()[sl,None,None]*k*np.cos(t)
        predicted = 20*np.log10(np.maximum(abs((np.exp(1j*phase)*s*weights).sum(axis=(1,2)))/weights.sum(),1e-10))
        choose = ok.ravel()[sl] & (predicted>=20*np.log10(abs((s*weights).sum())/weights.sum())-30)
        error.extend((measured.ravel()[sl]-predicted)[choose])
    return len(error), holes, max(abs(np.asarray(error)))


print('step,scene,cut,pixels,holes,max_db',flush=True)
for i in range(int(sys.argv[1])):
    idx = int(np.random.default_rng(i+scale).integers(3))
    w.plot_control_tabs.setCurrentIndex(1)
    w.btn_auto_plot.setChecked(False)
    select(idx,0)
    w.list_freq.selectAll()
    w.combo_isar_units.setCurrentText('m')
    w.status.clearMessage()
    w.btn_isar_image.click()
    wait(lambda:'image updated' in w.status.currentMessage())
    print(i,idx,0,*check_plot(amp(idx)),sep=',',flush=True)
    if i%5==0:
        w.btn_mask_cut.click()
        panel = w._mask_cut_panel
        wait(panel.load_button.isEnabled)
        canvas = w.plot_canvas
        canvas.draw()
        for place in [(-.4,-.20),(.4,-.20),(.4,.20),(-.4,.20),(-.4,-.20)]:
            for kind in ('motion_notify_event','button_press_event','button_release_event'):
                canvas.callbacks.process(kind,MouseEvent(kind,canvas,*panel.ax.transData.transform(place),
                                                          button=None if kind.startswith('motion') else 1))
        w.status.clearMessage()
        panel.finish.click()
        wait(lambda:'image updated' in w.status.currentMessage())
        (_,cut), = w._selected_datasets()
        print(i,idx,1,*check_plot(cut.rcs[:,0,:,0]),sep=',',flush=True)
        with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):
            w.btn_dataset_delete.click()
    w.plot_control_tabs.setCurrentIndex(0)
