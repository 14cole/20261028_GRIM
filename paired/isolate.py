"""Hold frequency, geometry and the intact field fixed while changing coarsening.
Only saved solutions are combined. Neither combination is used as a reference.
"""
from score import *
def load(t,f,cap):
    path=file(t,f,'raw','study' if cap==8 else 'match',cap)
    return json.loads(path.read_text()),np.load(path.with_suffix('.npz'))
out=[]
for t,f in [('A',2.97),('A',3),('D',3.02),('E',3)]:
    ref,_,ok,ang,_=truth(t,f)
    assert ok.all()
    orig_m,orig=load(t,f,8)
    for cap in [8,4,2,1]:
        m,d=load(t,f,cap)
        assert m['fill']['cert'] and m['match']['cert'] and orig_m['base']['cert']
        for mode in ['fixed','shared']:
            z=d['fill']-(orig['base'] if mode=='fixed' else d['match'])
            for i,p in enumerate(['HH','VV']):
                level=-db(ref[i]/max(abs(ref[i])))
                err=db(z[i]/ref[i]);k=np.argmax(abs(err))
                row=dict(tag=t,f=f,cap=cap,plain=mode,pol=p,n_fill=m['fill']['panels'],
                    n_plain=orig_m['base']['panels'] if mode=='fixed' else m['match']['panels'],
                    worst_angle=ang[k],worst_db=err[k],worst_depth=level[k],
                    worst_pct=100*abs(abs(z[i,k])-abs(ref[i,k]))/max(abs(ref[i])),
                    broadside_db=err[18],top30_max=max(abs(err[level<=30])),gate=m['match']['signal_check'] if mode=='shared' else '')
                out.append(row)
                if i==0 or t=='D':
                    print('%s %g %s %s %d | worst %+8.4f peak zone %8.4f broadside %+8.4f'%(t,f,p,mode,cap,err[k],row['top30_max'],err[18]))
save('isolate',out)
