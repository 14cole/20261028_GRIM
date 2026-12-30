"""Check the failure examples and both deliberate faults from stored data in seconds."""
import score
from pair import verify,Unmatched
import numpy as np,json
from air import compare
def read(path,field):
    d=np.load(path.with_suffix('.npz'));m=json.loads(path.read_text())
    assert m['fill']['cert'] and m[field]['cert']
    if field=='match':verify(d['fill_edges'],d['match_edges'])
    return d['fill']-d[field]
def show(t,f,p,theta,step=5):
    idx=0 if p=='HH' else 1
    r,b,ok,ang,checks=score.truth(t,f,step)
    j=np.flatnonzero(ang==theta)[0]
    assert ok[idx,j]
    old=score.file(t,f,'raw','study')
    new=score.selected(t,f,'lip32')
    x=r[idx,j];pk=max(abs(r[idx]))
    print(f'{t} {f:g} GHz {p} {theta:g} deg, reference {abs(x):.8g}, depth {max(0.,-score.db(x/pk)):.4f} dB')
    for label,path,field in [('Automatic',old,'base'),('Replay',old,'match'),('Graded',new,'match')]:
        if step==.5:
            path=score.file(t,f,'cost/'+dict(Automatic='base',Replay='replay',Graded='graded')[label],field,step=step)
        z=read(path,field)[idx,j]
        print(f'  {label:12} {abs(z):.8g}, {score.db(z/x):+.5f} dB, {100*abs(abs(z)-abs(x))/pk:.6f}% of peak')
        if label=='Graded':assert abs(score.db(z/x))<=3 and abs(score.db(z/b[idx,j]))<=3
def faults():
    d=np.load(score.selected('A',3,'lip32').with_suffix('.npz'))
    a=d['match_edges'].copy()
    verify(a,d['fill_edges'])
    a[0,0]+=1.e-6
    try:verify(a,d['fill_edges'])
    except Unmatched:print('Detected one micrometer displacement.')
    else:raise AssertionError('missed mesh damage')
    r,b,ok,*_=score.truth('A',3)
    z=r[0];i=np.argmin(abs(z));peak=max(abs(z))
    assert ok[0,i] and abs(z[i])<peak*.01
    damaged=z[i]+.01*peak*z[i]/abs(z[i])
    assert abs(score.db(damaged/z[i]))>3
    print(f'Detected +1% of peak at {i*5} deg, {score.db(damaged/z[i]):.4f} dB.')
if __name__=='__main__':
    for args in [('A',2.95,'HH',90),('A',2.97,'HH',90),('A',3,'HH',90),('E',3,'HH',180),('E',3,'HH',90),('E',3,'HH',10),('E',3,'HH',20),('D',3.02,'VV',175)]:
        show(*args)
    show('A',3,'HH',172.5,.5)
    for u in ['meters','inches']:
        p=score.file('E',3,'air32','match',unit=u)
        for row in compare(p):
            print('E 3 GHz same trench',u,row['pol'],row['worst_angle'],'deg',round(row['error_db'],5),'dB',round(row['mag_pct'],6),'% of peak')
    faults()
