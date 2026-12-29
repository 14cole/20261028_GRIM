"""Independent direct exp sum for gate and checks against Sector Stats."""
from types import SimpleNamespace
from measure import *
from GRIM_Backend.plotting.modes.sector_stats_mode import cut_statistics

n = 512
r = np.arange(-n//2,n//2)*C/(2*(F[1]-F[0])*n)
inside = abs(r)<=.11
edge = np.clip((.11-abs(r[inside]))/.022,0,1)
w = np.sin(np.pi*edge/2)**2
M = np.exp(1j*r[inside,None]*(K-K[0]))
H = M.T @ (w[:,None]*M.conj())/n
H /= H.sum(axis=0)
rows = list(csv.DictReader(open(OUT/'sweep.csv')))
base = None
errors = []
for row,(name,unit,v,x) in zip(rows,experiments(),strict=True):
    assert row['name']==name and float(row['value'])==v
    if name=='gate_outside':
        ideal = (T + 10**(v/20)*ph(0,.31))@H
        errors.append(np.max(abs(db(x)-db(ideal))))
    cut = SimpleNamespace(azimuths=A,dataset=grid(x),frequency_indices=np.arange(len(F)),
                          azimuth_indices=np.arange(len(A)),elevation_index=0,polarization_index=0,
                          sector=SimpleNamespace(period=360))
    s = cut_statistics(cut,90)
    if base is None:
        base = s
    for col,key in [('mean','mean'),('median','median'),('p90','percentile'),('maximum','max')]:
        errors.append(abs(10*np.log10(s[key]/base[key])-float(row[col])))
print(len(rows),'cases, max checked discrepancy (dB)',max(errors))
assert max(errors)<1e-7
