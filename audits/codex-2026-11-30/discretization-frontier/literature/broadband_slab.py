"""One-dimensional, real-valued Yee control with a finite, lossless dielectric layer.

Each run is one normal incidence. One broadband pulse yields all requested tones.
Units are SI. H is scaled by the vacuum impedance and dt = dx/c in 1D vacuum.
"""
import argparse
import json
import resource
import time
from pathlib import Path

import numpy as np


C = 299792458.0
N = 2.2
FRONT = 0.0
THICKNESS = 0.012
SOURCE = -0.085
PROBE = -0.045
TONES = np.array([2.0, 5.0, 10.0, 15.0]) * 1e9


def time_trace(dx, duration, material):
    cells = round(0.32 / dx)
    x = -0.16 + np.arange(cells + 1) * dx
    dt = dx / C
    t = (np.arange(round(duration / dt)) + 1) * dt
    E = np.zeros_like(x)
    H = np.zeros(cells)
    eps = np.ones_like(x)
    if material:
        fill = np.clip(np.minimum(x + dx/2, FRONT + THICKNESS)
                       - np.maximum(x - dx/2, FRONT), 0, dx) / dx
        eps += fill * (N*N - 1)
    inv_eps = 1 / eps[1:-1]
    monitor, src = [int(round((location - x[0]) / dx)) for location in (PROBE, SOURCE)]
    trace = np.empty_like(t)
    tau = 17e-12
    pulse = ((t - 9*tau)/tau) * np.exp(-0.5*((t - 9*tau)/tau)**2)
    for step, injected in enumerate(pulse):
        left, right = E[1], E[-2]
        H -= E[1:] - E[:-1]
        E[1:-1] -= inv_eps * (H[1:] - H[:-1])
        E[src] += injected
        E[0], E[-1] = left, right
        trace[step] = E[monitor]
    return t, trace


def reference():
    r01 = (1-N)/(1+N)
    phase = np.exp(-2j * 2*np.pi*TONES*N*THICKNESS/C)
    return (r01 - r01*phase)/(1 - r01*r01*phase)


def run(dx, duration, output):
    start = time.perf_counter()
    t, ref = time_trace(dx, duration, False)
    _, total = time_trace(dx, duration, True)
    deembed = np.exp(2j * (2*np.pi*TONES/C) * (FRONT-PROBE))
    oscillations = np.exp(-2j*np.pi * TONES[:, None] * t[None, :])
    inc = oscillations @ ref
    reflection = (oscillations @ (total-ref)) / inc * deembed
    absolute = np.abs(reflection-reference())
    stem = f"slab-{round(dx*1e6)}um-{round(duration*1e12)}ps"
    np.savez_compressed(output/(stem+'.npz'), seconds=t, hertz=TONES, vacuum_probe=ref,
                        slab_probe=total, result=reflection, analytic=reference())
    record = {'dx_mm':dx*1000,'duration_ns':duration*1e9,'steps_per_pass':len(t),
              'cells':round(0.32/dx),'spectral_errors_abs':absolute.tolist(),
              'max_error_over_reference_peak':float(absolute.max()/np.abs(reference()).max()),
              'relative_incident_spectrum':(np.abs(inc)/np.abs(inc).max()).tolist(),
              'wall_seconds_including_two_updates_and_npz_write':time.perf_counter()-start,
              'peak_rss_mib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024}
    (output/(stem+'.json')).write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps(record))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('dx_um',type=float,choices=(1000,500,250,125))
    parser.add_argument('duration_ps',type=float,choices=(2000,4000))
    parser.add_argument('output',type=Path)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=True,parents=True)
    run(args.dx_um*1e-6,args.duration_ps*1e-12,args.output)
