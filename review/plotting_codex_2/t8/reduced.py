"""Reduced two-frequency and one-channel failures plus full ISAR and CLI controls."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import warnings

import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from chains import (C, DOWN, FORMATS, OUT, SIGN_FIELDS, UP, RcsGrid, factor,
                    load_dataset, save, transforms, write)
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.datasets.phase_conventions import declared_range_phase_sign, declared_time_sign

UNITS = dict(azimuth='deg', elevation='deg', frequency='Hz')
GAIN = 20*np.log10(2.)


def sign_test(folder):
    """Two frequencies give a closed-form 6.0206 dB error when sign is lost."""
    rows = []
    f = np.array([9.e9, 10.e9])
    x = C/12.e9
    for claim in SIGN_FIELDS:
        g = RcsGrid([0.], [0.], f, ['VV'], units=UNITS,
                    rcs=np.exp(-4j*np.pi*f*x/C).reshape(1,1,2,1),
                    extra={claim: 'exp(-jwt)'})
        for route in ['direct', 'gain', 'phase', 'twice', 'csv', 'simple']:
            h = g
            if route == 'gain':
                h = transforms.offset_db(g, GAIN)
            elif route == 'phase':
                h = transforms.shift_dataset(g, phase_degrees=30.)
            elif route in ('csv', 'simple'):
                h = load_dataset(write(g,folder,route,np.random.default_rng(8)))
            elif route == 'twice':
                h = transforms.translate_phase_center(h, x_m=x/2, y_m=0., z_m=0.)
            t = transforms.translate_phase_center(h, x_m=x/2 if route=='twice' else x, y_m=0., z_m=0.)
            b = transforms.decimate_axis(t, axis='frequency', factor=2, mode='coherent')
            expected = GAIN if route=='gain' else 0.
            got = 10*np.log10(b.power.item())
            rows.append(dict(declaration=claim,route=route,sign_before_last_shift=declared_time_sign(h) or 'missing',
                             got_dB=f'{got:.6f}',truth_dB=f'{expected:.6f}',error_dB=f'{got-expected:.6f}'))
    save('minimal.csv', rows)
    rows = []
    for claim in ('range_phase_convention','amplitude_convention'):
        g = RcsGrid([0.], [0.], f, ['VV'], units=UNITS,
                    rcs=np.exp(-4j*np.pi*f*x/C).reshape(1,1,2,1),
                    extra={claim:'field ~ exp(+j2kR)/R'})
        for route in ('direct','gain','csv'):
            h = (g if route=='direct' else transforms.offset_db(g, GAIN) if route=='gain'
                 else load_dataset(write(g,folder,route,np.random.default_rng(8))))
            t = transforms.translate_phase_center(h, x_m=x, y_m=0., z_m=0.)
            b = transforms.decimate_axis(t, axis='frequency', factor=2, mode='coherent')
            expected = GAIN if route=='gain' else 0.
            got = 10*np.log10(b.power.item())
            rows.append(dict(declaration=claim,route=route,range_sign=declared_range_phase_sign(h) or 'missing',
                             got_dB=f'{got:.6f}',truth_dB=f'{expected:.6f}',error_dB=f'{got-expected:.6f}'))
    save('range_law.csv', rows)


def images(folder):
    a = np.linspace(-5.,5.,61)
    freq = np.linspace(9.e9,11.e9,81)
    iq = factor(a,np.array([0.]),freq,[-.3,-.2,0.],-1)
    rows = []
    fig, axes = plt.subplots(1,3,figsize=(12,4.3),layout='constrained')
    for claim in SIGN_FIELDS:
        g = RcsGrid(a, [0.], freq, ['VV'], units=UNITS, rcs=iq, extra={claim:'exp(-jwt)'})
        for route in ('direct', 'gain', 'csv', 'simple'):
            h = (g if route=='direct' else transforms.offset_db(g, GAIN) if route=='gain'
                 else load_dataset(write(g,folder,route,np.random.default_rng(8))))
            r = form_isar(h,reconstruction='backprojection',aperture_mode='coherent',
                          retain_complex=True)[0][0]
            x,y = r['x_range'],r['y_range']
            m = 20*np.log10(r['magnitude'].astype(float))
            i,j = np.unravel_index(m.argmax(),m.shape)
            reference = GAIN if route=='gain' else 0.
            center = m[np.argmin(abs(x-.2)),np.argmin(abs(y-.3))]
            rows.append(dict(declaration=claim,route=route,peak_x_m=f'{x[i]:.5f}',peak_y_m=f'{y[j]:.5f}',
                             peak_dB=f'{m.max():.4f}',truth_dB=f'{reference:.4f}',
                             at_truth_dB=f'{center:.4f}',error_dB=f'{center-reference:.4f}'))
            if claim=='amplitude_convention' and route!='simple':
                ax = axes[('direct','gain','csv').index(route)]
                mesh = ax.pcolormesh(x,y,m.T,shading='auto',vmin=-45,vmax=7,cmap='magma')
                ax.set(title={'direct':'Input', 'gain':'After +6.02 dB offset',
                              'csv':'After detailed CSV round trip'}[route],
                       xlim=(-.62,.62),ylim=(-.62,.62),xlabel='Cross-range (m)',aspect='equal')
                ax.scatter([.2],[.3],s=340,facecolors='none',edgecolors='cyan',linewidths=1.6)
    fig.colorbar(mesh, ax=axes,label='Image amplitude (dB)',shrink=.8)
    axes[0].set_ylabel('Downrange (m)')
    fig.suptitle('One point at the cyan ring  •  exp(−jwt) declared only in amplitude_convention',
                 fontsize=14,weight='bold')
    fig.savefig(OUT/'time_sign.png',dpi=145)
    save('focus.csv',rows)


def sign_guard(folder):
    """Does losing the declaration also defeat the CLI mixed-time rejection?"""
    root = Path(folder)

    def sample(value, claim, declaration):
        return RcsGrid([0.],[0.],[10.e9],['VV'],units=UNITS,
                       rcs=np.full((1,1,1,1),value),extra={claim:declaration})

    a = sample(2j,'time_convention','exp(+jwt)').save(str(root/'left.grim'))
    rows = []
    for claim in SIGN_FIELDS:
        cases = [('explicit negative',sample(-2j,claim,'exp(-jwt)')),
                 ('negative after gain',transforms.offset_db(sample(-1j,claim,'exp(-jwt)'),GAIN)),
                 ('normalized positive',sample(2j,claim,'exp(+jwt)'))]
        for name, grid in cases:
            b = grid.save(str(root/'right.grim'))
            output = root/('guard'+str(len(rows))+'.grim')
            result = subprocess.run([sys.executable,'GRIM_Backend/run_headless.py',a,b,
                                     '--operation','coherent-add','--output',str(output)],
                                    capture_output=True,text=True)
            if result.returncode:
                assert 'different time' in result.stderr and not output.exists()
                status, power = 'refused', ''
            else:
                status, power = 'combined', load_dataset(str(output)).power.item()
            rows.append(dict(field=claim,case=name,actual=status,actual_m2=power,
                             physical_sum_if_normalized_m2=16.))
    save('time_guard.csv',rows)


def cli(folder):
    rows = []
    root = Path(folder)
    for fmt in FORMATS:
        # Minimum 37 frequencies for PTM. PIO and PTM need uniform axes.
        n = 37 if fmt=='ptm' else 2 if fmt=='pio' else 1
        az = [0., 1.] if fmt in ('ptm','pio') else [0.]
        f = np.linspace(9.e9,10.e9,n)
        for channel in ('VV','VH'):
            base = np.ones((len(az),1,n,1),complex)
            left = RcsGrid(az,[0.],f/1.e9,[channel],rcs=base,units=dict(UNITS, frequency='GHz'),
                           extra={'polarization_basis':UP,'time_convention':'exp(+jwt)'})
            right = RcsGrid(az,[0.],f/1.e9,[channel],rcs=-base if channel=='VH' else base,
                            units=dict(UNITS,frequency='GHz'),extra={'polarization_basis':DOWN,'time_convention':'exp(+jwt)'})
            # Before serialization the physical sum must work in the opposite basis.
            np.testing.assert_allclose(left.coherent_add(right).power,4.)
            a = left.save(str(root/'reference.grim'))
            b = write(right,folder,fmt,np.random.default_rng(93))
            same = load_dataset(a).coherent_add(load_dataset(b))
            target = str(root/'out.grim')
            result = subprocess.run([sys.executable,'GRIM_Backend/run_headless.py',a,b,
                                     '--operation','coherent-add','--output',target],
                                     capture_output=True,text=True,check=True)
            got = load_dataset(target)
            np.testing.assert_allclose(got.power,same.power)
            np.testing.assert_allclose(got.power,got.power.flat[0],atol=1.e-9)
            level = got.power.flat[0]
            rows.append(dict(route=fmt,pol=channel,n_freq=n,n_az=len(az),expected_m2=4.,
                             actual_m2=f'{level:.8g}',history_mentions_basis=int(
                                 'basis' in (got.history or '').lower()),stderr_mentions_basis=int(
                                 any(v in result.stderr.lower() for v in ('basis','v direction','cross-pol')))))
    save('headless.csv',rows)


if __name__ == '__main__':
    with TemporaryDirectory() as folder, warnings.catch_warnings():
        warnings.simplefilter('ignore')
        sign_test(folder)
        images(folder)
        cli(folder)
        sign_guard(folder)
