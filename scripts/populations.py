from probe import *
# [1,0,missing,100] at f=1, [4,0,36,400] at f=2. First level above zero
# has mass 2/3 vs 3/4. P20 is zero. Rejoining even and odd rows must not
# change membership. 0/360 disagreement is absent, first and repeated agree.
source=make('whole',[0,13,48,250,360],[1,0,9,100,1],fs=[1,2],phase=False)
rows=source.read_text().splitlines()
rows.pop(3)
source.write_text('\n'.join(rows)+'\n')
for name,lines in [('a',rows[1::2]),('b',rows[2::2])]:
    (out/(name+'.part')).write_text('\n'.join(lines)+'\n')
combined=out/'joinedRows.csv'
combined.write_text(rows[0]+'\n'+(out/'b.part').read_text()+(out/'a.part').read_text())
zero=make('zero',[0,20,60],[0,0,0],phase=False)
load(source,combined,zero)
select(0,1)
checks(p.frequency_list,[0,1])
panel('Exceedance')
for pl,count,share in zip(p.preview_plan.slides[0].plots,[3,4],[200/3,75]):
    for s in pl.plot.series:
        check('count',s.sample_count,count)
        check('mass',s.y[1],share)
    check('note','Invalid' in pl.plot.note,count==3)
    check('zero note','Zero' in pl.plot.note,True)
export('joinedRows')
q=band(0,360,50)
for s in q.series:check('rank',s.y,db([1,4]))
p.scale_mode_combo.setCurrentIndex(1)
p.y_min_spin.setValue(-20)
p.y_max_spin.setValue(30)
p.y_step_spin.setValue(10)
q=band(0,360,20)
for s in q.series:check('zero rank',s.y,[-np.inf,-np.inf])
select(2)
p.scale_mode_combo.setCurrentIndex(0)
q=panel('Azimuth sector')
check('all zero sectors',np.isneginf(q.series[0].y[::3]).sum(),2)
check('zero sector note','not drawn' in q.note,True)
q=panel('Exceedance')
check('zero exceedance',q.series[0].y,[0,0])
