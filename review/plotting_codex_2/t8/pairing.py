"""Cross-channel and seam challenge, no conventions intentionally omitted."""
import warnings
import numpy as np
from chains import DOWN, UP, SIGN_FIELDS, RcsGrid, factor, save


def check(case):
    rng = np.random.default_rng(case+19856)
    sign = -1 if case%2 else 1
    rad = case%4 < 2
    pol = np.array(['HH','HV','VH','VV'])
    n = int(rng.choice([8,16,36]))
    e = np.array([0.])
    f = np.array([8.8,9.,9.2])*1.e9
    coeff = np.exp(1j*rng.uniform(-np.pi,np.pi,(2,4)))
    centers = rng.uniform(-.08,.08,(2,3))
    moment = SIGN_FIELDS[case//4%3]
    first = DOWN if case%8<4 else UP

    def source(a, basis, time, order):
        points = sum(factor(np.asarray(a),e,f,pt,1)*amp*scale for pt,amp,scale in
                     zip(centers,coeff,[1.,.3]))
        if basis==DOWN:
            points *= np.array([1,-1,-1,1])
        if time==-1:
            points = points.conj()
        return points[..., order]

    def build(start, basis, time, closed):
        a = np.linspace(start,start+360,n+int(closed),endpoint=closed)
        perm = rng.permutation(4)
        values = source(a, basis,time,perm)
        extra = {'polarization_basis':basis, moment:'exp(+jwt)' if time==1 else 'exp(-jwt)'}
        return RcsGrid(np.deg2rad(a) if rad else a,e,f,pol[perm],rcs=values,
                       units=dict(azimuth='rad' if rad else 'deg',elevation='deg',frequency='Hz'),
                       extra=extra)

    a = build(0,first,sign,False)
    second = UP if first==DOWN else DOWN
    b = build(0,second,sign,False)
    c = build(-180,second,sign,case%3==0)
    opposite = build(0,second,-sign,False)
    try:
        a.coherent_add(opposite)
        raise AssertionError('opposite time sum allowed')
    except ValueError as exc:
        assert 'time' in str(exc)
    rows = []
    for op, r, gain in [('add',a.coherent_add(b),2.),
                        ('stitch',RcsGrid.stitch_many(a,c,policy='coherent-mean'),1.),
                        ('join',RcsGrid.join_many(a,c),1.)]:
        coords = np.degrees(r.azimuths) if rad else r.azimuths
        order = [list(pol).index(p) for p in r.polarizations]
        assert len(np.unique(np.round(coords%360,6)%360)) == n and len(order)==4
        exact = source(coords,first,sign,order)*gain
        db = abs(20*np.log10(abs(r.rcs/exact))).max()
        phase = abs(np.angle(r.rcs/exact,deg=True)).max()
        rows.append(dict(case=case,operation=op,max_dB=db,max_deg=phase))
    return rows


if __name__=='__main__':
    rows = []
    with warnings.catch_warnings():
        warnings.simplefilter('ignore')
        for case in range(768):
            try:
                rows.extend(check(case))
            except Exception:
                print('case',case)
                raise
    summary = []
    for op in ('add','stitch','join'):
        group = [r for r in rows if r['operation']==op]
        summary.append(dict(operation=op,n=len(group),max_dB=max(r['max_dB'] for r in group),
                            max_deg=max(r['max_deg'] for r in group)))
    save('pairing.csv',summary)
