"""Randomized numerical line readback via the renderer used by recorded scripts."""
import numpy as np
from chains import RcsGrid, UP, DOWN, SIGN_FIELDS, SCALE, save, factor
from GRIM_Backend.scripting.plotting import plot_datasets


def test(case):
    rng = np.random.default_rng(60230+case)
    mode = ['azimuth_rect','azimuth_polar','frequency','elevation_sweep'][case%4]
    phase = bool((case//4)%2)
    unit = str(rng.choice(list(SCALE)))
    rad = bool(rng.integers(2))
    start = rng.choice([-180.,0.])
    a = np.linspace(start,start+360,16,endpoint=False)
    e = np.linspace(-45.,45.,7)
    f = np.linspace(8.,12.,15)*1.e9
    pol = rng.permutation(['VH','HV','HH','VV'])
    amplitudes = np.exp(1j*rng.uniform(-np.pi,np.pi,4))
    z = sum(factor(a,e,f,rng.uniform(-.2,.2,3),1)*mag*amplitudes
            for mag in (1.,.3,.15))
    negative, down = rng.integers(2,size=2)
    if negative:
        z = z.conj()
    if down:
        z *= np.array([-1 if ch in ('VH','HV') else 1 for ch in pol])
    u = 'rad' if rad else 'deg'
    g = RcsGrid(np.radians(a) if rad else a, np.radians(e) if rad else e,
                f/SCALE[unit],pol,rcs=z,units=dict(azimuth=u,elevation=u,frequency=unit),
                extra={str(rng.choice(SIGN_FIELDS)):'exp(-jwt)' if negative else 'exp(+jwt)',
                       'polarization_basis':DOWN if down else UP})
    axis = dict(azimuth_rect=0,azimuth_polar=0,frequency=2,elevation_sweep=1)[mode]
    ix = [int(rng.integers(n)) for n in z.shape]
    ix[axis] = slice(None)
    values = z[tuple(ix)]
    expected = np.angle(values,deg=True) if phase else 20*np.log10(abs(values))
    sel = [np.atleast_1d(v[i]).tolist() for v,i in zip([g.azimuths,g.elevations,g.frequencies],ix)]
    fig = plot_datasets([('sample',g)],mode=mode,azimuths=sel[0],elevations=sel[1],
                        frequencies=sel[2],polarization=pol[ix[3]],phase=phase)
    line = fig.axes[0].lines[0]
    x,y = line.get_xdata(),line.get_ydata()
    delta = y-expected
    if phase:
        delta = (delta+180)%360-180
    xp = np.radians(a) if mode=='azimuth_polar' else np.asarray(sel[axis])
    np.testing.assert_allclose(x,xp,atol=1.e-8)
    assert np.isfinite(y).all() and len(y)==len(values)
    fig.clear()
    return dict(case=case,mode=mode,unit='deg' if phase else 'dB',
                cells=len(y),max_error=f'{abs(delta).max():.7g}')


if __name__=='__main__':
    rows=[]
    for case in range(1024):
        if case%100==0:
            print(case,flush=True)
        try:
            rows.append(test(case))
        except Exception:
            print('case',case)
            raise
    save('lines.csv',rows)
