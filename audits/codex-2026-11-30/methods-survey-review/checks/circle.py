"""Finite-channel lossless scattering and deep extinction against the exact PEC disk."""
from pathlib import Path
import json
import numpy as np
from scipy import special

here = Path(__file__).resolve().parent
output = here / 'results'
output.mkdir(exist_ok=True)
inc = np.arange(0, 360, 2)
obs = np.arange(360)
theta = np.deg2rad(obs)
rows = []
for ka in (12, 30, 60):
    high = int(ka + 10 * ka**(1/3) + 20)
    n = np.arange(-high, high + 1)
    harmonics = np.exp(1j * np.outer(theta, n))
    rel_angles = (180 + obs[None, :] - inc[:, None]) % 360
    for pol in ('TE', 'TM'):
        if pol == 'TE':
            coef = -special.jvp(n, ka) / special.h2vp(n, ka)
        else:
            coef = -special.jv(n, ka) / special.hankel2(n, ka)
        f_ref = harmonics @ coef
        peak = abs(f_ref[180])
        spread = abs(np.dot(np.exp(1j * np.pi*n),coef*(abs(n)>high-8))) / peak
        assert spread < 1e-12
        for cutoff in [int(q*ka) for q in (.70, .85, .95, 1.4)] + [high]:
            keep = abs(n) <= cutoff
            f = harmonics @ (keep * coef)
            both = f[rel_angles]
            inc_id = np.arange(len(inc))
            angular_mean = np.mean(abs(both)**2, axis=1)
            energy = np.max(abs(angular_mean + both[inc_id,(180+inc)%360].real) / angular_mean)
            reciprocity = np.max(abs(both[:,::2] - both[:,::2].T)) / np.max(abs(both))
            ext = {}
            for radius in (0.35, 0.7, 0.98, 1.0):
                partial = harmonics @ (np.power(1j,n%4) * special.jv(n,ka*radius) * keep)
                ext[str(radius)] = float(np.max(abs(np.exp(1j*ka*radius*np.cos(theta)) - partial)))
            mono = both[inc_id,inc]
            error = np.max(abs(mono-f_ref[180]))/peak
            name = f'ka{ka}-{pol}-m{cutoff}'
            np.savez_compressed(output/(name+'.npz'), incidence_deg=inc, observation_deg=obs, amplitude_relative_angle=f, reference_relative_angle=f_ref, monostatic=mono)
            rows.append(dict(ka=ka, degree=cutoff, polarization=pol, monostatic_peak_error=float(error),
                             bistatic_peak_error=float(np.max(abs(f-f_ref)) / np.max(abs(f_ref))),
                             fractional_energy_defect=float(energy),reciprocity_defect=float(reciprocity),
                             interior_plane_wave_residual=ext,reference_last_8_modes=float(spread)))
(output/'summary.json').write_text(json.dumps(rows,indent=2)+'\n')
for row in rows:
    if row['ka']==60 and row['degree'] in (51,57):
        print(row)
