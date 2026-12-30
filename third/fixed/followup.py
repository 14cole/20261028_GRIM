"""Uninstrumented GHOST rerun for the E single-edge discrepancy. See FOLLOWUP.md."""
from run import pair,draw,controls,angles,scale_snapshot_panel_density,root
from analyze import score,datafile,save
import numpy as np
import sys
here=root/'followup'
freq=2.95
def solve(kind,unit,factor):
    text=draw('E',kind,unit)
    (here/f'E_{unit}_{kind}.geo').write_text(text)
    shape=pair.build_geometry_snapshot(*pair.parse_geometry(text))
    if factor!=1:shape=scale_snapshot_panel_density(shape,factor)
    result=pair.s.solve_monostatic_rcs_2d(shape,[freq],angles.tolist(),geometry_units=unit,
                                         execution_options=controls)
    meta=result['metadata']
    assert meta['quality_gate']['passed'] and not meta.get('mesh_convergence_certified')
    assert meta['mesh_strategy_used']=='local' and meta['linear_node_count']>=3*meta['panel_count']
    return pair.amplitudes(result),meta['panel_count']
def compute(path,unit,factor):
    data={}
    for role,kind in [('filled','fill'),('intact','plain'),('simple','one')]:
        data[role],data[role+'_panels']=solve(kind,unit,factor)
        print(unit,factor,kind,'panels',data[role+'_panels'],flush=True)
    np.savez(path,**data)
def summary():
    r,b,ok,theta,_=score.truth('E',freq)
    assert ok.all()
    baseline=np.load(datafile('E',freq).with_suffix('.npz'))
    rows=[]
    for unit,factor in [('meters',1),('inches',1),('meters',1.5)]:
        path=here/f'E_2.95_{unit}_{factor:g}.npz'
        if not path.exists() or '--redo' in sys.argv:compute(path,unit,factor)
        d=np.load(path)
        if unit=='meters' and factor==1:
            for role in ('filled','intact','simple'):assert np.array_equal(baseline[role],d[role])
        for method,other in [('fixed','intact'),('one','simple')]:
            z=d['filled']-d[other]
            for i,pol in enumerate(['HH','VV']):
                ref=r[i];pk=max(abs(ref))
                error=score.db(z[i]/ref)
                second=score.db(z[i]/b[i])
                delta=score.db(z[i]/baseline[method+'_diff'][i])
                for j,look in enumerate(theta):
                    rows.append(dict(unit=unit,density=factor,method=method,pol=pol,angle=look,
                                     filled_panels=int(d['filled_panels']),intact_panels=int(d[other+'_panels']),
                                     db=error[j],mode_db=second[j],change=delta[j],observed=abs(z[i,j]),
                                     expected=abs(ref[j]),depth=max(0.,-score.db(ref[j]/pk)),
                                     mag_pct=100*abs(abs(z[i,j])-abs(ref[j]))/pk,miss=abs(error[j])>3))
                if i==0:
                    j=np.argmax(abs(error))
                    print(f'{unit} {factor:g} {method} HH max {error[j]:+.6f} dB at {theta[j]:g} deg, misses {theta[abs(error)>3]}, max shift {max(abs(delta)):.7g} dB')
    save('followup.csv',rows)
if __name__=='__main__':
    here.mkdir(exist_ok=True)
    summary()
