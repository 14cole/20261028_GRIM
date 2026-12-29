from probe import *
from PySide6.QtCore import QItemSelectionModel
# Selection omits the 10-degree peak. The 40-degree peak keeps the axis tall enough.
# Retaining the sweep selection or refusing the handoff are both safe.
load(make('subset',[0,10,20,30,40],[1,10,1,1,10],phase=False))
tab('Plotting')
window.table.selectRow(0)
pump()
for omit in [False,True]:
    window.list_az.selectAll()
    if omit:
        v=window.list_az
        v.selectionModel().select(v.model().index(1,0),QItemSelectionModel.Deselect)
    pump()
    button('Azimuth (Rect)').click()
    pump(.4)
    expected=[0,20,30,40] if omit else [0,10,20,30,40]
    print(window.status.currentMessage())
    print([(l.get_xdata(),l.get_ydata()) for l in window.plot_ax.lines][:2])
    x=window.plot_ax.lines[0].get_xdata()
    check('plot inputs',x[np.isfinite(x)],expected)
    tab('PPT')
    click('Use current Plotting')
    print('handoff',p.last_error)
    if not p.last_error:
        q=panel()
        print('preview',q.series[0].x,p.axis_warning_label.text())
        check('PPT selection',q.series[0].x,expected)
        if omit:ink('subset',10,10,5,False)
    tab('Plotting')
