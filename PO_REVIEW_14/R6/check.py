"""Transfer the fixed interior test to the conical hull."""
import sys
import numpy as np
from cone import HERE,geometry,probes,base
from magcone import cone
sys.path.insert(0,str(HERE.parent/"R5"))
from check import metrics,METHOD
from tables import db,report,draw,save,pd,levels

def main(make):
    p,i=geometry()
    assert p.shape==(96,871,4,3) and i.max()==167136
    rows=[];res=[];stats=[];smooth=[];cost=[]
    for g in (12,8):
        z=np.load(HERE/f'M{g}.npz')
        np.testing.assert_allclose(z['panels'],cone('cone',.81*.299792458/10,g),atol=1.e-14)
        m=z['modes']
        assert z['GHz']==10. and m.shape==(35,3,2) and z['diag'][:,1].max()<1.e-8
        np.testing.assert_allclose(z['amp'],m.sum(0),atol=1.e-13)
        smooth.append(m)
        cost.append(dict(grade=g,nodes=int(z['n']),cpu_s=float(z['cpu_s']),wall_s=float(z['wall_s']),
            peak_MiB=float(z['peak_MiB']),max_condition=z['diag'][:,0].max(),
            max_residual=z['diag'][:,1].max(),last_dB=abs(db(m.sum(0))-db(m[:-1].sum(0))).max()))
    save(HERE,'smooth.csv',pd.DataFrame(cost),make)
    z=np.load(HERE/'baseline.npz')
    b=z['orders']
    assert b.shape==(49,18,3,2) and z['diag'][:,1].max()<1.e-9
    np.testing.assert_allclose(b,np.roll(b,3,axis=1),atol=1.e-10,rtol=0)
    for tag,rule,x in [('cone','Q246',base()),('matched','Q346',b[:,:3])]:
        subset=[];r=[]
        metrics(HERE/(tag+'.npz'),x,probes(),rule,smooth,subset,r,stats,10000.)
        rename={m:rule if j==0 else rule+' '+m for j,m in enumerate(METHOD)}
        for frame in subset:
            frame['method']=frame.method.map(rename)
            rows.append(frame)
        for item in r:
            item['method']=rename[item['method']]
            res.append(item)
    tim=[]
    for case in ('cone','matched'):
        z=np.load(HERE/f'{case}.npz')
        for mode,j in [('plain',0),('inside',2)]:
            ref=np.load(HERE/f'{case}_time_{mode}.npz')
            e=abs(ref['orders']-z['orders'][j]).max()
            assert e<2.e-10
            a,b,c=ref['cost']
            tim.append(dict(case=case,mode=mode,cpu_s=a,wall_s=b,peak_MiB=c,replay_m=e))
    save(HERE,'single.csv',pd.DataFrame(tim),make)
    ghosts=[]
    for case in 'AB':
        with np.load(HERE.parent/'R4'/f'{case}_option.npz') as tab:
            assert tab['GHz']==10 and tab['ghost'].shape==(72,3,2)
            np.testing.assert_allclose(tab['amp']-tab['po']+tab['alone'],tab['ghost'],atol=2.e-12,rtol=0)
            ghosts.append(tab['ghost'])
    np.testing.assert_allclose(*ghosts,atol=1.1e-9,rtol=0)
    rows.append(levels(10000.,'total','Tab GHOST bare',ghosts[0],[v.sum(0) for v in smooth]))
    save(HERE,'internal.csv',pd.DataFrame(res),make)
    save(HERE,'timing.csv',pd.DataFrame(stats),make)
    d=report(HERE,rows,make)
    if make:
        draw(HERE,'reference.png',d[d.part=='total'],['Tab GHOST bare','Q246','Q346','Q346 Weight 1'],
            '10 GHz   ·   Cone   ·   Complete bare return','Smooth magnetic')
        for part in ['total','pair']:
            for rule in ['Q246','Q346']:
                draw(HERE,f'{part}_{rule}.png',d[d.part==part],[rule]+[rule+' '+k for k in METHOD[1:]],
                    '10 GHz   ·   Cone   ·   '+('Bare return' if part=='total' else 'Orders ±6'),'Smooth magnetic')
    print('Verified held-out interior test, reference controls and',len(d),'levels.')
if __name__=='__main__':main('generate' in sys.argv)
