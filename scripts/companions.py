"""361c02f9 cases C and D and controls. Equal angular coverage on both
rows should transfer. A sector reference should not broaden the second row."""
from probe import *
from PySide6.QtCore import QItemSelectionModel
def pattern(name,axis):
    a=np.array(axis)
    return make(name,a,np.where((a%360==70)|(a%360==270),2.,1.),phase=False)
load(pattern('sector',range(40,121,10)),pattern('circle',range(0,360,10)),
     pattern('signed',range(-180,180,10)),pattern('same',range(0,360,10)))
w=window
for polar,first,second in [(True,0,None),(True,0,1),(False,1,3),(False,1,2)]:
    tab('Plotting')
    table=w.table
    table.clearSelection()
    table.setCurrentCell(first,0)
    table.selectRow(first)
    if second is not None:
        table.selectionModel().select(table.model().index(second,0),
            QItemSelectionModel.Select|QItemSelectionModel.Rows)
    pump()
    w.list_az.selectAll()
    button('Azimuth (Polar)' if polar else 'Azimuth (Rect)').click()
    pump(.5)
    live=[]
    for line in w.plot_ax.lines:
        x=np.array(line.get_xdata())
        if polar:x=np.rad2deg(x)
        live.append(len(np.unique(np.round(x[np.isfinite(x)],6))))
    print('live',polar,first,second,live)
    check('looks in Plotting',live,[9 if polar else 36]*(1 if second is None else 2))
    tab('PPT')
    click('Use current Plotting')
    if p.last_error:
        print('refused',p.last_error)
        continue
    q=panel()
    a,b=q.x_limits
    visible=[len(s.x) if polar else sum(a<=x<=b for x in s.x) for s in q.series]
    print('PPT',[(s.label,len(s.x)) for s in q.series],a,b,visible,p.axis_warning_label.text())
    check('visible angles',visible,live)
    export(f'transfer{first}_{second}')
