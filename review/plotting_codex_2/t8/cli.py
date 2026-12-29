"""Randomized subprocess checks for all four CLI combination operations."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from chains import DOWN, UP, SCALE, RcsGrid, axes, factor, load_dataset, save, write

PROGRAM = [sys.executable, 'GRIM_Backend/run_headless.py']
POL = np.array(['VV','HH','HV','VH'])
POLICIES = ('priority-first','priority-last','power-mean','coherent-mean')


def launch(sources, output, *options, reject=False):
    result = subprocess.run([*PROGRAM,*map(str,sources),'-o',str(output),*options],
                            capture_output=True,text=True)
    if reject:
        assert result.returncode != 0 and not output.exists(), options
        return result.stderr
    result.check_returncode()
    return load_dataset(str(output))


def sample(case, root):
    rng = np.random.default_rng(case+290517)
    a = np.linspace(-4.,4.,int(rng.choice([7,13,19])))
    el = np.array([-2.,3.])
    freq = np.linspace(9.,11.,9)*1.e9
    coord = 'rad' if case%2 else 'deg'
    unit = list(SCALE)[case//2%4]
    sign = -1 if case//8%2 else 1
    basis = DOWN if (case%3==1) else UP
    alternate = UP if basis==DOWN else DOWN
    folder_input = bool((case//3)%2)
    formats = rng.permutation(['grim','csv'])

    def field():
        z = sum(m*factor(a,el,freq,rng.uniform(-.15,.15,3),sign)*
                np.exp(1j*rng.uniform(-np.pi,np.pi,4)) for m in (1.,.24,.12))
        return z

    A,B = field(),.42*field()
    invert = np.array([1.,1.,-1.,-1.])
    split = int(rng.integers(1,len(freq)-1))

    def create(which, channels, band, sub, *, opposite_time=False):
        use = (A if which==0 else B)[:, :, band]
        # A and B were constructed in the first basis.
        z = use if which==0 else use*invert
        if opposite_time:
            z = z.conj()
        convention = 'exp(+jwt)' if sign*(1-2*opposite_time)==1 else 'exp(-jwt)'
        g = RcsGrid(a if coord=='deg' else np.radians(a), el, freq[band]/SCALE[unit],POL[channels],
                    rcs=z[...,channels],
                    units=dict(azimuth=coord,elevation='deg',frequency=unit),
                    extra=dict(polarization_basis=basis if which==0 else alternate,
                               time_convention=convention))
        temp = Path(write(g,sub,formats[which],rng))
        path = sub/(str(which)+temp.suffix)
        temp.rename(path)
        return path

    p1,p2 = rng.permutation(4),rng.permutation(4)
    complete, partial = root/'complete',root/'partial'
    complete.mkdir()
    partial.mkdir()
    both = [create(0,p1,slice(None),complete),create(1,p2,slice(None),complete)]
    parts = [create(0,p1,slice(None,split),partial),create(1,p2,slice(split,None),partial)]
    # Predicted IQ (None means only power is defined) and power.
    plus = abs(A)**2+abs(B)**2
    joined = np.concatenate([A[:, :, :split],B[:, :, split:]],axis=2)
    expected = {'join':(joined,abs(joined)**2),
                'coherent-add':(A+B,abs(A+B)**2), 'incoherent-add':(None,plus),
                'priority-first':(A,abs(A)**2), 'priority-last':(B,abs(B)**2),
                'power-mean':(None,plus/2), 'coherent-mean':((A+B)/2,abs((A+B)/2)**2)}
    rows = []
    for mode,(iq,power) in expected.items():
        paths = parts if mode=='join' else both
        sources = ['--folder',paths[0].parent] if folder_input else paths
        options = ['--operation',mode] if mode not in POLICIES else [
            '--operation','stitch','--stitch-policy',mode]
        got = launch(sources,root/(mode+'.grim'),*options)
        # Convert labels back to the independently generated source order.
        ix = [list(got.polarizations).index(code) for code in POL]
        for vals, ref, tolerance in zip(axes(got),(a,el,freq),(1.e-6,1.e-6,1.e-2)):
            np.testing.assert_allclose(vals,ref,rtol=0,atol=tolerance)
        lev = 10*np.log10(got.power[...,ix]/power)
        assert np.isfinite(lev).all()
        if iq is None:
            assert got.phase_coverage()=='none'
            phase = ''
        else:
            phase_err = abs(np.angle(got.rcs[...,ix]/iq,deg=True))
            assert np.isfinite(phase_err).all()
            phase = f'{phase_err.max():.7g}'
        rows.append(dict(case=case,operation=mode,files='+'.join(formats),
                         folder=int(folder_input),sign=sign,first_basis='up' if basis==UP else 'down',
                         azimuth=coord,frequency=unit,cells=lev.size,
                         max_abs_dB=f'{abs(lev).max():.7g}',max_abs_deg=phase))
    if case==0:
        # A strict mixed-time rejection, conflicting join and read-only audit.
        wrong = create(1,p2,slice(None),root,opposite_time=True)
        err = launch([both[0],wrong],root/'mixed.grim','--operation','coherent-add',reject=True)
        assert 'time' in err.lower()
        err = launch(both,root/'overlap.grim','--operation','join',reject=True)
        assert 'overlap' in err.lower() or 'conflict' in err.lower()
        result = subprocess.run([*PROGRAM,*map(str,both),'--audit'],capture_output=True,text=True,check=True)
        assert len(json.loads(result.stdout)['datasets'])==2
    return rows


if __name__=='__main__':
    results = []
    for case in range(24):
        print(case,flush=True)
        with TemporaryDirectory() as folder:
            results.extend(sample(case,Path(folder)))
    save('cli.csv', results)
