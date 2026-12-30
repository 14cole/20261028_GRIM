"""Recheck the worst saved samples and both faults, without solving new fields."""
import numpy as np
from run import root,score,pair
import analyze as report
def evidence():
    samples=[]
    for t,c in score.cases.items():
        for f in c[-1]:
            p=report.datafile(t,f)
            if not p.exists():p=p.with_name(p.name.replace('_screen','_fixed'))
            if p.exists():samples.extend(report.record(p))
    for rows in report.grouped(samples,['method','pol']):
        worst=max(rows,key=lambda s:abs(s['db']))
        print('{method:<7} {pol}  {case} {GHz:g} GHz {angle:3g} deg  |B| {observed:.8g} expected {reference:.8g}  {db:+.6f} dB ({boundary_db:+.6f} vs modes) and {magnitude_pct:.6g}% of peak at {depth:.4f} dB down'.format(**worst))
        print('Misses',sum(s['miss'] for s in rows),'of',len(rows))
    for x in samples:
        if x['method']=='fixed' and x['pol']=='HH' and x['case']=='A' and x['angle']==90:
            print('A {GHz:g} GHz at broadside HH, {db:+.6f} dB, {magnitude_pct:.6g}% of peak at {depth:.4f} dB down'.format(**x))
def faults():
    p=report.datafile('A',3)
    d=np.load(p.with_suffix('.npz'))
    vertices=d['copy_edges'].copy()
    pair.verify(d['filled32_edges'],vertices)
    vertices[1,0]+=1.e-6
    try:pair.verify(d['filled32_edges'],vertices)
    except pair.Unmatched:print('Caught 1 micrometer mismatched edge.')
    else:raise AssertionError('mesh mismatch went undetected')
    r,b,valid,theta,_=score.truth('A',3)
    row=r[0];j=np.argmin(abs(row));pk=max(abs(row))
    assert valid[0,j] and abs(row[j])<pk*.01
    damaged=row[j]+.01*pk*row[j]/abs(row[j])
    err=score.db(damaged/row[j])
    assert err>3 and score.db(damaged/b[0,j])>3
    print(f'Caught +1% of peak fault on A 3 GHz HH {theta[j]:g} deg ({err:+.5f} dB).')
    # Exercise the real analysis path on a damaged copy of a saved GHOST field.
    # The source archive stays untouched.
    from tempfile import TemporaryDirectory
    from pathlib import Path
    values=dict(d)
    values['filled'][0,j]+=.01*pk*row[j]/abs(row[j])
    values['fixed_diff']=values['filled']-values['intact']
    values['one_diff']=values['filled']-values['simple']
    with TemporaryDirectory(dir=root) as tmp:
        path=Path(tmp)/p.name
        path.write_bytes(p.read_bytes())
        np.savez(path.with_suffix('.npz'),**values)
        damaged=next(x for x in report.record(path)
                     if x['method']=='fixed' and x['angle']==theta[j] and x['pol']=='HH')
    assert damaged['miss'] and not damaged['disputed']
    print('Caught the same offset in the saved filled field at {db:+.6f} dB.'.format(**damaged))
if __name__=='__main__':evidence();faults()
