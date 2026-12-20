"""Output checks for offline study. Keep numerical and physical evidence separate."""
import numpy as np, math
DB=DEG=1.e-5
FLOOR=10**(-80/20)
ABS=FLOOR*math.sin(math.radians(DEG))
def outputs(test,ref):
    test,ref=np.asarray(test),np.asarray(ref)
    if test.shape!=ref.shape or ref.ndim!=2 or ref.shape[1]!=2 or not len(ref):raise ValueError('shape')
    if not (np.isfinite(test).all() and np.isfinite(ref).all()):raise ValueError('nonfinite')
    peak=np.max(abs(ref),axis=0)
    if not np.all(peak>0): raise ValueError('zero reference channel')
    strength=abs(ref)/peak
    use=strength>=FLOOR
    delta=abs(test-ref)/peak
    db=np.zeros_like(delta);angle=np.zeros_like(delta)
    with np.errstate(divide='ignore'):
        db[use]=abs(20*np.log10(abs(test[use])/abs(ref[use])))
    angle[use]=np.abs(np.angle(test[use]*ref[use].conj(),deg=True))
    zero=use & (abs(test)==0)
    angle[zero]=np.inf
    bad=((db>DB)|(angle>DEG)) & use
    below=(~use)&(delta>ABS)
    result=dict(points=test.size,below=int(np.sum(~use)),min_amp=strength.min(),
       vv=delta[:,0].max(),hh=delta[:,1].max(),field=delta.max(),old_field_ok=bool(delta.max()<=1e-10),
       db=db.max(),phase=angle.max(),db_miss=int(np.sum(db>DB)),phase_miss=int(np.sum(angle>DEG)),
       either_miss=int(bad.sum()),floor_err=delta[~use].max(initial=0.),floor_miss=int(below.sum()),
       complex_ratio=float((delta/np.maximum(strength,FLOOR)).max()),
       complex_ok=bool((delta/np.maximum(strength,FLOOR)).max()<=ABS/FLOOR),
       output_ok=bool(not (bad|below).any()))
    return result,dict(strength=strength,delta=delta,db=db,angle=angle,eligible=use)
def gate(test,ref,be,d,base):
    x,diff=outputs(test,ref)
    ph,eq=[np.concatenate([a[i] for a in be]) for i in [0,1]]
    n=2 if d['case'].startswith('null_') else x['points']
    assert len(ph)==len(eq)==n and np.isfinite(ph).all() and np.isfinite(eq).all() and min(ph.min(),eq.min())>=0
    sample=max((op[k] for op in d['operators'] for k in ('sampled_row_error','scaled_sampled_row_error','calibration_row_error','scaled_calibration_row_error') if k in op),default=None)
    x['max_sample_gate']=sample
    valid=bool(d['gate'] and base['gate'] and max(d['cond'],base['cond'])<=1.e6 and
               ph.max()<=1.e-12 and eq.max()<=1.e-12 and (sample is None or sample<=1e-11))
    x.update(checked_columns=n,physical=ph.max(),scaled=eq.max(),num_miss=int(((ph>1.e-12)|(eq>1.e-12)).sum()),
        numerical_ok=valid,strict_ok=valid and x['old_field_ok'],combined_ok=valid and x['output_ok'])
    return x,diff
