"""Compare the fixed smooth PEC spheres with their exact Mie backscatter."""
from pathlib import Path
import csv
import itertools
import numpy as np
import mpmath as mp
from scipy.special import spherical_jn, spherical_yn

HERE = Path(__file__).resolve().parent
C = 299792458
METHODS = ["PO","GHOST_option"]


def standard(mm, ghz, terms=60):
    """PEC Mie coefficients from spherical Bessel functions."""
    k = 2*np.pi*ghz*1e9/C
    x = k*mm/1000
    n = np.arange(1, terms+1)
    j, y = spherical_jn(n,x), spherical_yn(n,x)
    q = j + x*spherical_jn(n,x,True)
    r = y + x*spherical_yn(n,x,True)
    s = ((-1.)**n*(2*n+1)*(q/(q+1j*r)-j/(j+1j*y))).sum()
    return 10*np.log10(np.pi*abs(s/k)**2)


def check(mm, ghz):
    """Separate 60-digit evaluation via the Wronskian and a Hankel recurrence."""
    with mp.workdps(60):
        k = 2*mp.pi*ghz*10**9/C
        x = k*mm/1000
        prev = -1j*mp.exp(1j*x)
        cur = -(1+1j/x)*mp.exp(1j*x)
        s = 0
        for n in range(1, 101):
            deriv = prev - n*cur/x
            s += (-1)**n*(2*n+1)*(-1j)/(cur*deriv)
            prev, cur = cur, (2*n+1)*cur/x-prev
        return float(10*mp.log10(mp.pi*abs(s/k)**2))


def save(name, rows):
    with (HERE/name).open("w", newline="") as out:
        writer = csv.DictWriter(out, list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def report():
    raw = np.genfromtxt(HERE/'raw.csv', delimiter=',', names=True, dtype=None, encoding="utf8")
    keys = ["radius_mm","triangles","GHz","az_deg","el_deg","pol"]
    unique = [np.unique(raw[k]).tolist() for k in keys]
    assert [len(u) for u in unique] == [4,2,4,24,2,2]
    assert sorted(zip(*(raw[k] for k in keys))) == sorted(itertools.product(*unique))
    table = []
    for mm, f in itertools.product(unique[0], unique[2]):
        db = standard(mm,f)
        delta = abs(db-check(mm,f))
        if not delta < 1e-9:
            raise ArithmeticError((mm,f,delta))
        table.append(dict(radius_mm=mm,GHz=f,Mie_dBsm=db,abs_numerical_difference_dB=delta))
    save("reference.csv", table)
    ref = {(r['radius_mm'],r['GHz']): r['Mie_dBsm'] for r in table}
    peaks = {m:max(ref[m,f] for f in unique[2]) for m in unique[0]}
    scored = []
    for row in raw:
        mm, freq = row["radius_mm"], row["GHz"]
        truth = ref[mm, freq]
        out = {k:row[k] for k in keys}
        out.update(Mie_dBsm=round(truth,10), below_peak_dB=round(peaks[mm]-truth,9))
        for method in METHODS:
            value = row[method+"_dBsm"]
            out[method+"_dBsm"] = value
            out[method+"_minus_Mie_dB"] = round(value-truth,10)
        scored.append(out)
    save("looks.csv", scored)
    data = np.genfromtxt(HERE/"looks.csv",delimiter=",",names=True,dtype=None,encoding="utf8")
    groups = []
    for count, pol, method in itertools.product(unique[1],unique[-1],METHODS):
        chosen = data[(data["triangles"]==count)&(data["pol"]==pol)]
        def add(group, value, subset):
            err = subset[method+"_minus_Mie_dB"]
            worst = subset[np.argmax(abs(err))] if len(subset) else None
            groups.append(dict(triangles=count,pol=pol,method=method,group=group,value=value,
                               total=len(err),over3=int(np.sum(abs(err)>3)),
                               worst_signed_dB=worst[method+"_minus_Mie_dB"] if len(err) else ""))
        add("all","all",chosen)
        for f in unique[2]:
            add("GHz",f,chosen[chosen['GHz']==f])
        for mm in unique[0]:
            add("radius_mm",mm,chosen[chosen['radius_mm']==mm])
        for lo, hi in [(0,10),(10,20),(20,30),(30,40),(40, np.inf)]:
            depth = chosen["below_peak_dB"]
            add("below_peak_dB",f"[{lo},{hi})",chosen[(depth>=lo)&(depth<hi)])
        for lo, hi in [(-np.inf,-70),(-70,-50),(-50,-30),(-30,np.inf)]:
            level = chosen["Mie_dBsm"]
            add("Mie_dBsm",f"[{lo},{hi})",chosen[(level>=lo)&(level<hi)])
    save("counts.csv",groups)
    from charts import plot
    plot(data)


if __name__ == "__main__":
    report()
