"""Compare every computed frequency with a direct spherical series."""
from pathlib import Path
from .compact_report import collect


def main():
    band = collect('probe_band')
    skin = collect('probe_skin')
    f = band[0]
    assert len(band)==95 and len(skin)==18
    text = ['# Interior continuation and a hard impedance','',
        f"Linux x64, {f['cpu']}, one worker with one BLAS thread on a four-core quota shared "
        "with the larger calculations. Time is the sum of solver wall times within the group. "
        "Memory is the process high-water mark in MiB and can include preceding cases. "
        "For a sphere of radius 0.1 m evaluate 36 azimuths 10° apart at elevations 0° and 27°. "
        "Test both copolarized amplitudes directly against the spherical series at every "
        "frequency. Both channels have the same exact nonzero magnitude at each frequency. "
        "The cross channels should vanish. Report maximum leakage in meters. Use the supplied "
        "faceted ball as input. Its geometry and the remeshing approximation both affect "
        "agreement with a smooth sphere. No frequency interpolation is used.",'',
        '## Through the discrete metal pole','',
        'The center comes from the discrete eigenproblem in checks.resonance. The bare metal '
        'electric and combined equations keep the same 576 currents. The other cases can '
        'remesh as the frequency varies. Film means the local skin impedance 1 + 310j ohms. '
        'The solid and layer have εᵣ = 2.7 − 0.002j and μᵣ = 1.17 − 0.001j. The physical '
        'layer is 12 mm thick, backed by metal. The search locates a pole of the metal '
        'integral equation. These frequencies need not coincide with the most sensitive '
        'frequencies of each other problem. Interior field is the maximum over the '
        'continuation probes, normalized by the unit incident amplitude. Complex error '
        'is the maximum absolute error relative to the exact field at the same frequency.', '']
    def group(label,rows):
        assert all(r['threads']==r['workers']==1 and r['cpu']==f['cpu'] for r in rows)
        worst = max(rows,key=lambda r:r['worst_dB'])
        dof = [r['dof'] for r in rows]
        n = str(min(dof)) if max(dof)==min(dof) else f"{min(dof)}–{max(dof)}"
        return (f"| {label} | {n} | {sum(r['looks'] for r in rows)} | {sum(r['seconds'] for r in rows):.2f} "
                f"| {max(r['peak_MiB'] for r in rows):.1f} | {max(r['diagnostic']['max_field'] for r in rows):.5g} "
                f"| {max(r['residual'] for r in rows):.3g} | {worst['worst_dB']:.5g} "
                f"| {worst['ghz']:.7f} | {worst['worst_az']}, {worst['worst_el']}, {worst['channel']} "
                f"| {max(r['relative_complex_peak'] for r in rows):.4g} "
                f"| {max(r['leakage_m'] for r in rows):.3g} | {sum(bool(r['notices']) for r in rows)} / {len(rows)} |")
    header = ['| Model | Currents | Samples | Wall s | MiB | Interior | Residual | Worst dB | GHz | Az, el, pol | Complex | Cross m | Warnings |',
              '|:---|:---|---:|---:|---:|---:|---:|---:|---:|:---|---:|---:|---:|']
    names = [('efie','Electric'),('cfie','Combined'),('film','Film'),('solid','Solid'),('layer','Layer')]
    text.extend(header)
    for key,label in names:
        text.append(group(label,[r for r in band if r['name']==key]))
    text.extend(['','A small linear residual and apparently accurate backscatter coexist with a '
        'large nonphysical interior field at the pole. Only the electric-only run produced '
        'that large excursion. The hard film carries a warning about surface waves. '
        'The raw logs include the full warning texts and worst directions for each frequency.','',
        '## Near a minimum of the impedance sphere','',
        'Zoom in on a local minimum of the same film series. Compare the smaller mesh to '
        'the standard area target. The incident-field consistency check alone is not a '
        'bound on phase or on error in the weaker scattered wave. Even where the '
        'magnitude passes, inspect the complex error.','',*header])
    for m in [400,2600]:
        text.append(group(f'Film minimum {m}',[r for r in skin if r['minimum']==m]))
    text.extend(['','## Reproduce from tools/FULL_WAVE','',
        '```bash','export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1',
        'nice -n 15 python -m checks.probe_sweep --threads 1 --minimum 400 --start 1.31059574154 --stop 1.31959574154 --count 19 >results/probe_band.jsonl',
        'for m in 400 2600; do',
        '  nice -n 15 python -m checks.probe_sweep --threads 1 --minimum "$m" --start 1.175 --stop 1.215 --count 9 --names film || exit',
        'done >results/probe_skin.jsonl',
        'python -m checks.probe_report',
        '```',''])
    Path('results/PROBES.md').write_text('\n'.join(text),encoding='utf8')


if __name__=='__main__':
    main()
