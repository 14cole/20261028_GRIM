"""Expect 101 identical mathematical frequencies. A single opposing sample
must not support two different panels, and order must not change membership."""
from probe import *
def hz(name,axis,unit='Hz'):
    f=make(name,[0,90],[1,2],fs=range(1,len(axis)+1),phase=False)
    rows=list(csv.reader(f.open()))
    for row in rows[1:]:
        row[5:7]=[str(float(axis[int(row[5])-1])),unit]
    with f.open('w',newline='') as stream: csv.writer(stream).writerows(rows)
    return f
a=np.linspace(8.,18.,101)
b=8e9+np.arange(101)*1e8
az=np.arange(3600)/10
load(hz('float',a*1e9),hz('int',b),hz('fGHz',a,'GHz'),hz('iGHz',b/1e9,'GHz'),
     make('wide',az,np.ones(len(az)),phase=False),
     make('round',az.astype('f4').astype(float),np.ones(len(az)),phase=False),
     hz('two',[10,10.0000016,11],'GHz'),hz('one',[10.0000008,11],'GHz'),
     hz('round1',np.arange(80,181)/10*1e9))
for pair in [(0,1),(8,1),(2,3),(4,5)]:
    select(*pair)
    x,y=(e.grid for e in p._selected_entries())
    aligned=x.align_to(y,mode='intersect')
    if pair[0]==4:
        q=panel('Exceedance')
        print('az count PPT, align',q.series[0].sample_count,len(aligned.azimuths),p.axis_warning_label.text())
        check('whole',q.series[0].sample_count,3600)
        for mode in ['0_360','-180_180']:
            from GRIM_Backend.reports.plot_data import get_plot_availability
            print('after wrap',mode,len(get_plot_availability([('x',x.wrap_azimuth(mode)),('y',y.wrap_azimuth(mode))]).azimuths))
    else:
        panel('Azimuth — rectangular')
        axis=np.array(p._availability.frequencies)
        print(pair,'PPT, align',len(axis),len(aligned.frequencies),'missing',np.setdiff1d(np.arange(80,181),np.round(axis*(10 if pair==(2,3) else 1e-8))),repr(p.axis_warning_label.text()))
        check('expected all',len(axis),101)
select(6,7)
choose('Azimuth — rectangular')
def match():
    print('frequencies',p._availability.frequencies,p.selected_frequencies())
    checks(p.frequency_list,range(p.frequency_list.count()))
    assert p.build_preview(),p.last_error
    plots=[s.plot for s in p.preview_plan.slides[0].plots]
    for q in plots:
        print(q.title,[(x.label,x.y[0]) for x in q.series])
    check('unique indices',len({next(x.y[0] for x in q.series if x.label=='one') for q in plots}),len(plots))
    return len(plots)
before=match()
export('manytoone')
p.dataset_list.move_rows_to_insertion([6],8)
p.dataset_list.order_changed.emit()
after=match()
check('reorder',after,before)
