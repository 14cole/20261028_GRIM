from probe import *
# [0,180,360,540] makes two passes. Selecting the first three should give 0,10,40 dB => p90=40.
# Distinct 10 GHz and 10.00001 GHz (10 kHz) traces require unambiguous titles.
# At 0°,180°,360°,540° vs 0°,180°,540° one of four is missing.
load(make('long',[0,180,360,540],[1,10,10000,1000],phase=False),
     make('short',[0,180,540],[1,10,1000],phase=False),
     make('close',[0,90],[1,10],fs=[10,10.00001],phase=False),
     make('weak',[0,10,20,30],[1e-10,1,1,1],phase=False),
     make('fine',[0,90,180,270],[1,10,100,1000],phase=False),
     make('tilt',[0,90.0000015,180,270],[1,10,100,1000],phase=False))
select(0)
q=band(0,540,90)
check('full multirevolution',q.series[0].y,[40])
q=band(0,360,90)
print(q.title,p.axis_warning_label.text())
check('first three',q.series[0].y,[40])
export('long')
select(0,1)
q=panel('Exceedance')
print(q.note,p.axis_warning_label.text())
check('warn missing 360','1 of 4' in p.axis_warning_label.text(),True)
select(2)
checks(p.frequency_list,[0,1])
print('frequencies',p.selected_frequencies())
for kind in ['Azimuth — rectangular','Exceedance','Azimuth sector']:
    q=panel(kind)
    titles=[pl.plot.title for pl in p.preview_plan.slides[0].plots]
    print(titles)
    check('distinct '+kind,len(set(titles)),2)
    data=export('titles'+q.kind)
    check('manifest title count',len(set(v['title'] for v in data['slides'][0]['plots'])),2)
select(3)
q=panel('Exceedance')
print(q.x_limits,q.series[0],p.axis_warning_label.text())
check('step at zero',q.series[0].y[-2],75)
print('tail endpoint versus displayed edge',q.series[0].x[-1],q.x_limits[1])
export('weak')
select(4,5)
q=panel()
print(q.note,p.axis_warning_label.text())
check('near miss notice','1 of 4' in p.axis_warning_label.text(),True)
check('no spurious Wrap advice','Apply Wrap' in p.axis_warning_label.text(),False)
from GRIM_Backend.reports.plot_data import get_plot_availability
for mode in ['0_360','-180_180']:
    wrapped=[(row.name,row.grid.wrap_azimuth(mode)) for row in p._selected_entries()]
    check('after Wrap '+mode,len(get_plot_availability(wrapped).azimuths),3)
