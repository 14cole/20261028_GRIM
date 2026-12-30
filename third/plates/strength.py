"""Quantify planted HH errors as fractions of a single plate return."""
from score import *
if __name__=='__main__':
    r=Replay(root/'runs'/'metal_16_meters')
    rows=[]
    for g in r.faults():
        if g['check']!='shortcut':continue
        i=g['plate']; t=g['angle']
        j=np.flatnonzero(looks==t)[0]
        raw=np.load(r.p/f'{i}_feature_b.npz')['z'][1,:len(looks)]
        q=dict(plate=i,theta=t,raw_m=abs(raw[j]),raw_peak_m=max(abs(raw)),delta_m=g['delta_m'],
               inject_local_pct=100*g['delta_m']/abs(raw[j]),inject_peak_pct=100*g['delta_m']/max(abs(raw)),
               inferred_dbsm=db(np.sqrt(4*np.pi)*r.ref[1,j])+g['error_db'],true_dbsm=db(np.sqrt(4*np.pi)*r.ref[1,j]))
        rows.append(q)
        print('{plate} {theta:g} {inject_local_pct:.4f}% local, {inject_peak_pct:.5g}% of plate peak, {inferred_dbsm:.6f} vs {true_dbsm:.6f} dBsm'.format(**q))
    write(root/'strength.csv',rows)
