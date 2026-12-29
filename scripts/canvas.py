from probe import *
from io import BytesIO
# Uniform at fixed f. Recipe should recover 20 log10(9). Only one row contributes.
load(make('canvas',range(-10,11),[1]*21,fs=[9+.1*i for i in range(21)]))
tab('Plotting')
w=window
w.table.selectRow(0)
pump()
def snapshot(fig):
    return (fig.dpi,tuple(fig.get_size_inches()),[(a.get_xlim(),a.get_ylim(),a.get_facecolor(),
            a.get_title(),[line.get_color() for line in a.lines],
            [t.get_fontsize() for t in [a.title,a.xaxis.label,a.yaxis.label]]) for a in fig.axes])
def draw(kind,key):
    button(kind).click()
    pump(.7)
    for _ in range(200):
        if not getattr(w,'_isar_busy',False):break
        pump(.1)
    print(kind,w.status.currentMessage())
    tab('PPT')
    print(p._figure_source.choices())
    context=w._plot_contexts[key]
    fig=context.plot_figure
    before=snapshot(fig)
    result=p.add_figure_to_deck(key)
    print(result,p.last_error)
    pump()
    if result:
        section=p.deck_sections()[-1]
        plot=section.plan.slides[0].plots[0].plot
        print(plot.title,[name for _,name,_ in section.sources])
        check(kind+' title',plot.title.split(' | ')[0] in section.label,True)
        check(kind+' sources',set(m[1] for m in section.sources)=={'canvas'},True)
        if snapshot(fig)!=before:print("state delta",[(x,y) for l,r in zip(snapshot(fig)[2],before[2]) for x,y in zip(l,r) if x!=y])
        if key=='isar':
            tab('Plotting');pump(.5);print('ISAR returned',snapshot(fig)[2][0][-1],before[2][0][-1]);tab('PPT')
        check(kind+' live state',str(snapshot(fig)[:2]),str(before[:2]))
        for x,y in zip(snapshot(fig)[2],before[2]):
            check('axes and colors',str(x[:-1]),str(y[:-1]))
            check('font within .1 pt',bool(np.allclose(x[-1],y[-1],atol=.1)),True)
        pic=Image.open(BytesIO(plot.image_png))
        print('size',pic.size)
        pic.thumbnail((600,360))
        pic.save(out/(kind[:3]+'.png'))
    return result
draw('Azimuth (Rect)','plotting')
click('Use current Plotting')
print('handoff',p.last_error,p.x_min_spin.value(),p.x_max_spin.value())
if not p.last_error:
    q=panel()
    check('setup',q.series[0].y,np.full(21,20*math.log10(9)))
tab('Plotting')
w.list_freq.selectAll()
draw('Waterfall','plotting')
tab('Plotting')
tab('ISAR')
w.list_freq.selectAll()
w.list_az.selectAll()
draw('ISAR (BETA)','isar')
if len(p.deck_sections())==3:
    check('both canvases',len(p._figure_source.choices()),2)
    data=export('captures')
    check('figure export pages',data['slide_count'],3)
    tab('Plotting')
    w.table.item(0,0).setText('changed')
    pump()
    tab('PPT')
    print('renamed',p._deck_warnings())
    check('rename',len(p._deck_warnings()),3)
    tab('Plotting')
    w.table.selectRow(0)
    button('Delete').click()
    pump()
    tab('PPT')
    check('deleted',len(p._deck_warnings()),3)
