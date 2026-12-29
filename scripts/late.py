"""A rename between request creation and publication must not change the
name recorded for the old picture. A source-free result is an unknown."""
from probe import *
w=window
load(make('earlier',list(range(20)),np.ones(20),fs=[1,2,3]))
tab('Plotting')
w.table.selectRow(0)
pump()
w._plot_async_threshold=1
item=w.table.item(0,0)
# No Qt event delivery between starting the worker and changing the table.
for i,kind in enumerate(('Frequency','Waterfall')):
    tab('Plotting')
    w.list_freq.selectAll()
    w.list_az.clearSelection(); w.list_az.item(0).setSelected(True)
    if i: w.list_az.selectAll()
    old=item.text()
    button(kind).click()
    print(kind,'pending',w._ordinary_plot_pending)
    assert w._ordinary_plot_pending
    item.setText('after'+str(i))
    pump(1)
    while w._ordinary_plot_pending:pump(.05)
    tab('PPT')
    ctx=w._plot_contexts['plotting']
    from matplotlib.text import Text
    texts=[t.get_text() for t in ctx.plot_figure.findobj(Text) if old in t.get_text()]
    print('drawn as',texts)
    assert texts
    assert p.add_figure_to_deck('plotting'),p.last_error
    s=p.deck_sections()[-1]
    print('saved names',[m[1] for m in s.sources],p.deck_list.item(i).text())
    check('rename during preparation',s.is_outdated(p._catalog),True)
    item.setText('later'+str(i))
    pump()
    check('after publication',s.is_outdated(p._catalog),True)
    if i==1:
        for ax in ctx.plot_figure.axes:
            for obj in (ax,*ax.lines,*ax.images,*ax.collections):
                if hasattr(obj,'_grim_datasets'):del obj._grim_datasets
        assert p.add_figure_to_deck('plotting')
        s=p.deck_sections()[-1]
        print('missing marks',len(s.sources),p.deck_list.item(2).text())
        check('missing marks',s.is_outdated(p._catalog),True)
