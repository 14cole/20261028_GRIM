"""Independent scalar check of the 30-degree VV result with the original samples."""
from pathlib import Path
from zipfile import ZipFile
import math,csv,sys
import numpy as np
HERE=Path(__file__).resolve().parent
freq=[2.58,5.12,7.]
def extract(closed,opened,archives):
    arrays={}
    for key,path in [('A',closed),('C',opened)]:
        with np.load(path) as z:
            assert z['polarizations'][0]=='VV'
            np.testing.assert_array_equal(z['azimuths'],np.arange(361)/2)
            np.testing.assert_array_equal(z['elevations'],[0.])
            for f in freq:
                idx,=np.where(z['frequencies']==f)[0]
                arrays[f'{key}_{f}_po']=z['rcs_complex'][:,0,idx,0]
        with ZipFile(Path(archives)/('IV'+key+'.zip')) as z:
            for name in z.namelist():
                if name.endswith('.V.txt') and name.startswith(('meas.m1','meas.m2')):
                    raw=np.loadtxt(z.open(name))
                    f=raw[0,0]/1e9
                    if f not in freq:continue
                    assert np.all(raw[:,0]==raw[0,0]) and np.all(raw[:,1]==90)
                    np.testing.assert_array_equal(raw[:,2],np.arange(721)/4)
                    model=name.split('_')[0][-2:]
                    arrays[f'{key}_{f}_{model}']=raw[:,3]
    np.savez(HERE/'vv.npz',**arrays)
def area(x):
    return math.fsum((a+b)*.5 for a,b in zip(x,x[1:]))/(len(x)-1)
if len(sys.argv)>1:extract(*sys.argv[1:])
data=np.load(HERE/'vv.npz')
with (HERE.parents[1]/'PO_REVIEW_2/R6/rule.csv').open() as f:
    th={r['sector']:float(r['threshold']) for r in csv.DictReader(f) if r['width']=='30' and r['pol']=='VV'}
rows=[]
for f in freq:
    for i in range(30,331):
        az=i*.5
        sector='nose' if az<=45 else 'tail' if az>=135 else 'side'
        def delta(method,full=False):
            vals=[]
            for source in 'AC':
                x=data[f'{source}_{f}_{method}']
                m=1 if method=='po' else 2
                x=x[m*(i-30):m*(i+30)+1:1 if full else m]
                vals.append(area(4*math.pi*abs(x)**2 if method=='po' else 10**(x/10)))
            return 10*math.log10(vals[1]/vals[0])
        predicted=delta('po')
        measured=delta('m1')
        if abs(predicted)<th[sector]:continue
        full=delta('m1',True)
        rows.append([f,az,sector,predicted,measured,full,delta('m2') if f!=2.58 else ''])
with (HERE/'verified.csv').open('w') as fp:
    w=csv.writer(fp,lineterminator='\n')
    w.writerow(['GHz','center','sector','PO','m1_0.5','m1_0.25','m2_0.5'])
    w.writerows(rows)
print('selected',len(rows),'correct',sum(x[3]*x[4]>0 for x in rows),
      'correct on native measurement grid',sum(x[3]*x[5]>0 for x in rows))
assert len(rows)==249 and all(x[3]*x[4]<0 and x[3]*x[5]<0 for x in rows)
