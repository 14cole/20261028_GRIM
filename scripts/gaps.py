from probe import *
# 20 dB peak at zero azimuth is separated by zero power from a finite pair.
load(make('broken',[0,30,60,90],[100,0,1,1],phase=False),
     make('joined',[0,30,60,90],[100,1,1,1],phase=False),
     make('only',[0],[100],phase=False))
for i,tag in enumerate(('broken','joined','only')):
    select(i)
    q=panel('Azimuth — rectangular')
    check(tag,q.series[0].y,[[20,np.nan,0,0],[20,0,0,0],[20]][i])
    ink(tag,0,20,18)
    if i!=2:
        choose('Azimuth — polar')
        ink(tag+'polar',0,20,24)
