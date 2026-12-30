"""Freeze the independent fields for the cases and angle list of ../plates."""
from pathlib import Path
import json
import numpy as np
from mirror import mirror,order
from plug import plug
root=Path(__file__).resolve().parent
angles=np.unique(np.r_[np.arange(0.,90.01,2.5),86.,87.,88.,89.,89.5,89.9])
cases={'metal':(.15,.15,1,1),'large':(.42,.42,1,1),'resin':(.15,.10,3.1-.09j,1),'magnet':(.15,.10,4-.4j,1.2-.3j)}
def check(a,b):
    assert np.isfinite(a).all() and np.isfinite(b).all()
    assert np.array_equal(abs(a)>0,abs(b)>0)
    mask=abs(b)>0
    ratio=a[mask]/b[mask]
    local=max(abs(ratio-1))
    peak=np.max(abs(a-b)/abs(b).max(axis=1,keepdims=True))
    db=max(abs(20*np.log10(abs(ratio))))
    assert local<.001 and peak<.0001 and db<.01
    return dict(max_db=float(db),max_complex_local=float(local),max_complex_peak=float(peak),scored=int(mask.sum()))
def save():
    a=dict(angles=angles)
    stats={}
    for name,args in cases.items():
        n=order(args[0])
        a[name]=mirror(angles,*args,n=n)
        a[name+'_fine']=mirror(angles,*args,n=n+14)
        stats[name]=dict(order=n,refined_order=n+14,**check(a[name],a[name+'_fine']))
    for name,delta in [('weak',.003),('half',.0015)]:
        a[name]=plug(angles,.12,.02,3-.03j,deps=delta,n=32)
        a[name+'_fine']=plug(angles,.12,.02,3-.03j,deps=delta,n=64)
        stats[name]=dict(order=32,refined_order=64,**check(a[name],a[name+'_fine']))
    np.savez(root/'fields.npz',**a)
    (root/'fields.json').write_text(json.dumps(stats,indent=2)+'\n')
    print(stats)
if __name__=='__main__':save()
