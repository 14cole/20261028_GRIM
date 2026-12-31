"""Replay the numerical comparisons without rebuilding the field matrices."""
import sys
from tables import Path,np,pd,ROOT,F,EL,electric,smooth,db,levels,record,report,draw,save
from solve import frames,geometry
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'PO_REVIEW_11/R1'))
from metrics import exact
make='generate' in sys.argv
cost=[]
def read(shape,kind,rule,f,method):
    z=np.load(HERE/f'{shape}_{kind}_{rule}_{f:.10g}.npz')
    assert z['MHz']==f and z['kind']==kind and z['shape']==shape and z['far']==rule
    coords,M,cuts=geometry(shape)
    np.testing.assert_array_equal(z['coordinates'],coords)
    np.testing.assert_array_equal(z['cut'],cuts)
    np.testing.assert_array_equal(z['az'],[0,5,10])
    np.testing.assert_array_equal(z['el'],EL)
    assert z['M']==M and z['sym']<1.e-8 and np.max(z['diag'][:,1])<2.e-10
    assert z['orders'].shape==(M//2+1,3,3,2)
    np.testing.assert_allclose(z['amp'],z['orders'].sum(0),atol=2.e-14)
    assert np.isfinite(z['orders']).all()
    frames(coords,M)
    cost.append(dict(method=method,MHz=f,az_cells=M,intervals=len(coords),panels=M*len(coords),
        unknowns=2*M*len(coords),far=rule,near=int(z['near']),assembly_s=float(z['assembly']),
        cpu_s=float(z['cpu']),wall_s=float(z['wall']),peak_MiB=float(z['peak']),
        disk_GB=float(z['disk'])/1.e9,reflection=float(z['sym']),cond6=z['diag'][6,0],
        max_condition=z['diag'][:,0].max(),max_residual=z['diag'][:,1].max()))
    return z
rows=[];checks=[]
for i in (12,48,96,144):
    method=f'S{i}'
    z=read('ball'+str(i),'33',3 if i==12 else 4,10000.,method)
    ref=[exact(10,.1016,n).repeat(2,axis=1) for n in [80,55]]
    rows.append(levels(10000.,'sphere',method,z['amp'],ref))
    if i==12:
        err=np.linalg.norm(z['amp']-z['direct'])/np.linalg.norm(z['direct'])
        assert err<1.e-10
        print('Compact dense relative discrepancy',err)
    assert np.max(abs(ref[0]-ref[1]))<1.e-14

for j,f in enumerate(F):
    controls=smooth(j)
    old=electric(j)
    record(rows,f,'Q346',old,controls,old)
    trials=[('wall','11',3,'P0'),('wall','33',3,'P2'),('wall6','33',3,'P2 rim')]
    if not j:trials+=[('wall','33',4,'P2 check')]
    for shape,kind,rule,m in trials:
        z=read(shape,kind,rule,f,m)
        a=z['orders']
        record(rows,f,m,a,controls,old)
        diff=a[:len(controls[0])]-controls[0,:,None]
        norms=np.linalg.norm(diff[:,:,[0,2]],axis=(1,2))
        for order,e in enumerate(norms):
            checks.append(dict(method=m,MHz=f,order=order,VV_rms_mm=e[0]*1000/np.sqrt(6),
                HH_rms_mm=e[1]*1000/np.sqrt(6),condition=z['diag'][order,0]))
        if m=='P2':standard=a
        if m in ['P2 rim','P2 check']:
            for part,n in [('total',None),('pair',6)]:
                vals=[x.sum(0) if n is None else x[n] for x in [a,standard]]
                print(m,part,f,'change dB',np.max(abs(db(vals[0])-db(vals[1]))))
save(HERE,'by_order.csv',pd.DataFrame(checks),make)
save(HERE,'resources.csv',pd.DataFrame(cost),make)
d=report(HERE,rows,make)
if make:
    draw(HERE,'sphere.png',d[d.part=='sphere'],['S12','S48','S96','S144'],
        '10 GHz   ·   101.6 mm PEC sphere','Exact series')
    for j,f in enumerate(F):
        for part in ['total','pair']:
            names=['Q346','P0','P2','P2 rim']
            if not j:names+=['P2 check']
            draw(HERE,f'{part}{j}.png',d[(d.part==part)&(d.MHz==f)],names,
                 f'{f:.3f} MHz   ·   '+('Bare vehicle' if part=='total' else 'Angular orders ±6'))
print('Verified sphere, magnetic controls, all modal sums and',len(d),'levels.')
