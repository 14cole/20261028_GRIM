"""Recompute all comparisons and verify the saved interior field tests."""
import sys
from test import HERE,WEIGHTS,NPTS,probes
sys.path.insert(0,str(HERE.parent/'R1'))
from tables import np,pd,F,save,smooth,electric,record,report,draw
METHOD=['Q346','Weight 0.1','Weight 1','Weight 10','Eight rings']
def metrics(path,base,loc,tag,ref,rows,res,stats,f):
    z=np.load(path)
    np.testing.assert_allclose(z['locations'],loc,atol=1.e-14,rtol=0)
    np.testing.assert_array_equal(z['weights'],WEIGHTS)
    np.testing.assert_array_equal(z['points'],NPTS)
    assert z['MHz']==f and z['direct']<1.e-8 and z['replay']<2.e-9 and z['dyadic']<1.e-6
    assert z['orders'].shape==(5,49,3,3,2)
    np.testing.assert_allclose(z['fields'],z['orders'].sum(1),atol=1.e-13)
    np.testing.assert_allclose(z['orders'][0],base,atol=2.e-9,rtol=1.e-7)
    assert z['energy'].shape==(49,3,5,18)
    assert z['current'].shape==(49,5,18)
    for k in ['orders','energy','current','maxsv']:assert np.isfinite(z[k]).all()
    # Parseval for unnormalized Fourier coefficients. Energy sums both signs.
    # Surface residual is scaled by the unit-flux test length.
    rms=np.sqrt(z['energy'].sum(0)/(96**2*np.array([1741,72,93])[:,None,None]))
    assert rms[0,0].max()<1.e-9
    assert np.all(np.diff(rms[0,:4],axis=0)>-1.e-11)
    assert np.all(np.diff(rms[1,:4],axis=0)<1.e-11)
    for j,name in enumerate(METHOD):
        record(rows,f,name,z['orders'][j],ref,base)
        for i in range(6):
            e=rms[:,j,i]
            res.append(dict(MHz=f,method=name,el_deg=[-60,0,60][i//2],pol=['VV','HH'][i%2],
                az_deg=0,surface_rms=e[0],fit24_rms=e[1],held31_rms=e[2],
                current_norm=np.linalg.norm(z['current'][:,j,i]),
                pair6_current_norm=z['current'][6,j,i],
                pair6_held31_rms=np.sqrt(z['energy'][6,2,j,i]/(96**2*93))))
    a,b=z['build'],z['solve']
    stats.append(dict(case=tag,MHz=f,electric_assembly_cpu_s=a[0],assembly_wall_s=a[1],
        assembly_MiB=a[2],disk_GB=a[3]/1.e9,inner_cpu_s=float(z['op_s']),
        solve_cpu_s=float(z['ls_s']),all_tests_cpu_s=b[0],tests_wall_s=b[1],tests_MiB=b[2],
        replay_m=float(z['replay']),qr_relative=float(z['direct']),dyadic_relative=float(z['dyadic']),
        dyadic_max=float(z['maxerr']),peak_sensitivity=z['maxsv'][:,0].max(),
        max_order=z['maxsv'][:,0].argmax(),pair6=z['maxsv'][6,0]))
def main(make):
    rows=[];res=[];stats=[]
    for j,tag in enumerate(('center','offset')):
        metrics(HERE/(tag+'.npz'),electric(j),probes(),tag,smooth(j),rows,res,stats,F[j])
    costs=[]
    for i,name in [(0,'plain'),(2,'inside')]:
        d=np.load(HERE/('time_'+name+'.npz'))
        delta=abs(d['orders']-np.load(HERE/'center.npz')['orders'][i]).max()
        assert delta<2.e-10
        cpu,wall,mem=d['cost']
        costs.append(dict(method=name,cpu_s=cpu,wall_s=wall,peak_MiB=mem,max_replay_m=delta))
    save(HERE,'single.csv',pd.DataFrame(costs),make)
    save(HERE,'internal.csv',pd.DataFrame(res),make)
    save(HERE,'timing.csv',pd.DataFrame(stats),make)
    d=report(HERE,rows,make)
    if make:
        for j,f in enumerate(F):
            for part in ['total','pair']:
                draw(HERE,f'{part}{j}.png',d[(d.part==part)&(d.MHz==f)],METHOD,
                    f'{f:.3f} MHz   ·   '+('Complete bare return' if part=='total' else 'Angular orders ±6'))
    print('Verified two internal tests, all surface replays and',len(d),'levels.')
if __name__=='__main__':main('generate' in sys.argv)
