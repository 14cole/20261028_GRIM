"""Small selectable test replay and full sweep. Does not call the production solver."""
import csv
import sys
import warnings
from independent import *
from tests.test_twod_small_bodies import groove

def assess(a,b):
    if not np.isfinite(a).all():
        return np.nan,np.nan
    return 100*np.max(abs(a-b))/np.max(abs(b)),max(abs(20*np.log10(abs(a/b))))

def owner(half,eps,pol,**kw):
    with warnings.catch_warnings(record=True) as seen:
        warnings.simplefilter('always')
        a=groove(R,B,half,F,pol,LOOKS,eps,**kw)
    if seen:
        print(pol,eps,'first warning at line',seen[0].lineno,seen[0].message)
    return a

def short():
    for pol in ['HH','VV']:
        a=owner(INTEGER,EPS,pol)
        b=solve_case(INTEGER,EPS,pol,N=96,M=60000)
        print(pol,'test',a,'independent',b)
        assert np.isfinite(b).all()
        assert not np.isfinite(a).all()

def full():
    rows=[]
    for label,half in [('nominal',HALF),('integer',INTEGER),('left',INTEGER*(1.-1.e-7)),
                       ('right',INTEGER*(1.+1.e-7))]:
        for pol in ['HH','VV']:
            data={}
            for name,eps in [('air',1.),('fill',EPS)]:
                seq=[]
                for N,M in [(48,180000),(96,180000),(192,180000),(192,360000)]:
                    seq.append(solve_case(half,eps,pol,N,M,pool=192))
                assert np.isfinite(seq).all()
                trial=owner(half,eps,pol)
                data[name]=np.array([*seq,trial])
            data['fill-air']=data['fill']-data['air']
            for name,(r48,r96,r192,r,trial) in data.items():
                print(label,pol,name,'48→96,96→192,tail,test (peak %,absolute dB)',
                      *(tuple(round(float(x),7) for x in assess(a,b))
                        for a,b in [(r48,r96),(r96,r192),(r192,r),(trial,r)]),flush=True)
                for j,theta in enumerate(LOOKS):
                    p=dict(case=label,half=half,pol=pol,fill=name,angle=theta)
                    for key,val in [('n48',r48),('n96',r96),('n192',r192),('ref',r),('test',trial)]:
                        p[key+'_re']=val[j].real
                        p[key+'_im']=val[j].imag
                    p['reference_level_db']=20*np.log10(abs(r[j])/np.max(abs(r)))
                    p['field_error_pct']=100*abs(r[j]-trial[j])/np.max(abs(r))
                    p['error_db']=20*np.log10(abs(trial[j]/r[j]))
                    rows.append(p)
    with open('sector.csv','w') as out:
        w=csv.DictWriter(out,list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)

if __name__=='__main__':
    full() if '--full' in sys.argv else short()
