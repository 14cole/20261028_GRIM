"""Independent synthetic RCS populations, scales and sector origin."""
from probe import *
def population(az):
    # Finite smooth peak over a -30 dBsm background. Distance from nose is circular.
    return 1e-3+.2*np.exp(-.5*(az/5.)**2)
def score(a,b,weights):
    order=np.argsort(b)
    rank=np.searchsorted(np.cumsum(weights[order]),.9*weights.sum())
    return db([np.average(b,weights=weights),b[order[rank]]])
axes=[np.arange(-180,180),np.r_[np.arange(-180,-20),np.arange(-200,200)/10.,np.arange(20,180)]]
names=['uniform','cluster']
paths=[]
for a,name in zip(axes,names):
    b=population(a)
    edges=np.diff(np.r_[a,a[0]+360])
    weights=(edges+np.roll(edges,1))/2
    print(name,len(a),'nose ±20 share',np.mean((a>=-20)&(a<20)),
          'by sample',score(a,b,np.ones(len(a))),'by arc',score(a,b,weights))
    paths.append(make(name,a,b,phase=False))
az=np.arange(-180,180)
flash=1e-8+10*np.exp(-.5*(az/1.8)**2)
shadow=np.where(np.abs(az)<40,1.e-10,0.1)
null=np.where(az==0,1.e-26,0.1)
cases=[('flash',flash),('shadow',shadow),('null',null),('two',np.array([1e-12,10.])),('three',np.array([1e-9,.1,.1]))]
for name,y in cases:
    paths.append(make(name,az if len(y)==360 else range(len(y)),y,phase=False))
# Nose exactly between two 30 degree bins. Shift the coordinate numbers by a degree.
narrow=np.where(np.abs(az)<=1,1.,.0001)
paths+=[make('nose',az,narrow,phase=False),make('minus',az+1,np.where(np.abs(az+1)<=1,1.,.0001),phase=False)]
load(*paths)
choose('Azimuth sector')
for i,a in enumerate(axes):
    select(i)
    p.sector_width_spin.setValue(360)
    p.sector_percentile_spin.setValue(90)
    values=[panel(mode).series[0].y[0] for mode in ['Mean power','Percentile (']]
    check('by sample',values,score(a,population(a),np.ones(len(a))))
    print('notices',p.axis_warning_label.text(),p.preview_plan.slides[0].plots[0].plot.note)
for i,(name,y) in enumerate(cases,2):
    select(i)
    q=panel('Azimuth — rectangular')
    levels=db(y)
    check(name,q.series[0].y,levels)
    print(name,'range',levels.min(),levels.max(),'automatic',q.y_limits,'hidden',sum(levels<q.y_limits[0]),p.axis_warning_label.text())
    if name=='shadow':
        export('shadow')
        p.scale_mode_combo.setCurrentIndex(1)
        p.y_min_spin.setValue(-110)
        p.y_max_spin.setValue(0)
        p.y_step_spin.setValue(10)
        q=panel()
        check('manual',q.series[0].y,levels)
        export('fullshadow')
        p.scale_mode_combo.setCurrentIndex(0)
choose('Azimuth sector')
p.sector_width_spin.setValue(30)
for i in (7,8):
    select(i)
    q=panel('Mean power')
    s=q.series[0]
    print('center bins',s.x[15:21:3],s.y[15:21:3], 'centered',db(np.mean(narrow[(az>=-15)&(az<15)])))
    expected=db([(1+29*.0001)/30,(2+28*.0001)/30])
    check("sector",s.y[15:21:3],expected if i==7 else expected[::-1])
