"""range_steps.py CHECKOUT: Az. vs D.R. of one target, sweeps whose frequency steps change; level of the peak against my own sum over the samples."""
import sys
from pathlib import Path
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
import numpy as np
from types import SimpleNamespace
from GRIM_Backend.plotting.modes import az_vs_range_mode as mode
C = 299_792_458.0


def profile(f, x, window='Hanning'):
    """GRIM's own steps for one look: frequency plan, resampling, transform -> (ranges, level in dB)"""
    history = np.exp(-4j*np.pi*f*x/C)[None, :]
    plan = SimpleNamespace(selection=(np.arange(1), None, np.arange(len(f)), None), dataset=SimpleNamespace(frequencies=f, units=dict(frequency='Hz')))
    freq, sampling = mode._frequency_plan(plan)
    from GRIM_Backend.plotting.modes.isar_mode import _window_array
    target = sampling['target']; taper = _window_array(window, len(target)); n = mode._range_fft_size(len(target), 1)
    _, uniform, weights, _ = mode._prepare_uniform_frequency_history(freq, history.astype(np.complex64), plan=sampling)
    image, _ = mode._form_range_image(uniform, weights, taper, n_fft=n)
    ranges = np.fft.fftshift(np.fft.fftfreq(n, d=float(np.mean(np.diff(target)))))*C/2
    return ranges, 20*np.log10(np.abs(image[0])+1e-30)


def own(f, x, ranges):
    """each sample counts with half the way to its neighbors, Hanning taper at its own place"""
    step = np.diff(f); share = np.r_[step[0], (step[1:]+step[:-1])/2, step[-1]]; w = share*(.5-.5*np.cos(2*np.pi*(f-f[0]+share[0]/2)/(np.ptp(f)+share[0]/2+share[-1]/2)))
    return 20*np.log10(np.abs(np.exp(4j*np.pi*np.multiply.outer(ranges, f)/C)@(w*np.exp(-4j*np.pi*f*x/C)))/w.sum()+1e-30)


ghz = lambda a, b, d: np.arange(round((b-a)/d)+1)*d+a
sweeps = {'8 to 12 GHz, 10 MHz throughout': ghz(8, 12, .01),
          '8 to 10 GHz in 10 MHz, 10 to 12 GHz in 20 MHz': np.r_[ghz(8, 10, .01), ghz(10.02, 12, .02)],
          '8 to 9 GHz in 20 MHz, 9 to 12 GHz in 10 MHz': np.r_[ghz(8, 9, .02), ghz(9.01, 12, .01)],
          '2 to 6 GHz in 25 MHz, 6 to 18 GHz in 50 MHz': np.r_[ghz(2, 6, .025), ghz(6.05, 18, .05)],
          '2 to 6 GHz in 10 MHz, 6 to 18 GHz in 50 MHz': np.r_[ghz(2, 6, .01), ghz(6.05, 18, .05)]}
print('level of the strongest pixel within 5 cm of the target, dB (GRIM / my sum over the samples), and strongest elsewhere')
for name, f in sweeps.items():
    f = f*1e9; coarse = np.diff(f).max(); limit = C/4/coarse; row = []
    for share in (0., .25, .5, .75, .95):
        x = share*limit; ranges, level = profile(f, x); near = abs(ranges-x) < .05; mine = own(f, x, ranges)
        far = abs(ranges-x) > .3; far &= abs(ranges) < limit
        row.append(f'{x:5.2f} m {level[near].max():6.2f}/{mine[near].max():6.2f} ({level[far].max():6.1f}/{mine[far].max():6.1f})')
    print(f'{name}: limit {limit:.2f} m\n    '+'\n    '.join(row))
