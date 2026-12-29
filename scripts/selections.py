"""Handoff with a contiguous polar sector. Then a seam missing at one end."""
from probe import *
angles=np.arange(0,360,10)
# At 270deg, a 3dB return should be absent. 70deg has the same level and stays.
y=np.where(((angles>=260)&(angles<=280))|(angles==70),2.,1.)
load(make('testSector',angles,y,phase=False))
w=window
for subset in [False,True]:
    tab('Plotting')
    w.table.selectRow(0)
    pump()
    for i in range(w.list_az.count()):
        w.list_az.item(i).setSelected(not subset or 4<=i<=12)
    button('Azimuth (Polar)').click()
    pump()
    live=np.rad2deg(w.plot_ax.lines[0].get_xdata())
    print('live',live)
    check('Plotting',live,angles[4:13] if subset else angles)
    tab('PPT')
    click('Use current Plotting')
    print(p.last_error)
    if not p.last_error:
        q=panel()
        print(q.x_limits,p.axis_warning_label.text(),q.series[0].x)
        check('PPT',q.series[0].x,angles[4:13] if subset else angles)
        ink('polar'+str(subset),270,float(db(2)),1.,not subset)
# Missing opening cell, no finite seam conflict.
source=make('missing',[0,90,180,360],[1,10,100,1000],fs=[1,2],phase=False)
rows=source.read_text().splitlines()
source.write_text('\n'.join(rows[:1]+rows[2:])+'\n')
load(source,make('open',[0,90,180],[1,10,100],fs=[1,2],phase=False))
choose('Exceedance')
p.x_scale_mode_combo.setCurrentIndex(0)
for ids in [(1,),(1,2)]:
    select(*ids)
    checks(p.frequency_list,[0])
    q=panel()
    s=q.series[0]
    print('missing',ids,q.note,s.x,s.y)
    check('seam usable',s.sample_count,3)
