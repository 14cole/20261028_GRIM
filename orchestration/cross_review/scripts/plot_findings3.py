"""Findings 8 and 12 of the reviewer of Plotting with the files that GRIM itself writes, and what the frame of a CSV file is."""
import os, sys, warnings, traceback
warnings.simplefilter('ignore')
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'plot_findings.py')).read().split('def f1():')[0])
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))


def f8():
    a = grid([0,90,180,270,360], 0, 9, ['HH'], np.array([np.nan,1,1,1,2], complex)); b = grid([-180,-90,0,90], 0, 9, ['HH'], np.array([1,1,2,1], complex))
    q = a.align_to(b, 'intersect'); print('Align to -180..90: azimuths', q.azimuths, 'power', np.round(q.rcs_power.ravel(), 3), '(right: 1 1 4 1)'); full = grid([0,90,180,270,360], 0, 9, ['HH'], np.array([2,1,1,1,2], complex)); print('  the same without the hole:', np.round(full.align_to(b, 'intersect').rcs_power.ravel(), 3))
    print('Overlap keeps', [x.azimuths.tolist() for x in RcsGrid.overlap_many(a, b)], 'without the hole', [x.azimuths.tolist() for x in RcsGrid.overlap_many(full, b)][0])


def f12():
    from GRIM_Backend.io.csv import write_flat_csv
    from GRIM_Backend.io.loaders import load_flat_csv
    from GRIM_Backend.datasets.phase_conventions import plot_phase_conventions
    from ghost_backend.assembly import fields
    from GRIM_Backend.datasets.metadata import __name__ as _
    texts = {'SENTRi': S, 'PO solver and Assembly': dict(phase_reference=fields.RADAR_COMPONENT_PHASE_REFERENCE, time_convention='exp(+jwt)', polarization_basis='earth V/H', complex_field_domain=fields.RADAR_COMPONENT_FIELD_DOMAIN),
        'GHOST round body': dict(phase_reference=fields.BOR_BODY_PHASE_REFERENCE, time_convention='exp(+jwt)', polarization_basis='earth V/H', complex_field_domain=fields.BOR_BODY_FIELD_DOMAIN), 'GHOST 2-D': dict(phase_reference=fields.PHYSICAL_2D_PHASE_REFERENCE, time_convention='exp(+jwt)', complex_field_domain=fields.PHYSICAL_2D_FIELD_DOMAIN, amplitude_convention=fields.PHYSICAL_2D_AMPLITUDE_CONVENTION)}
    az = np.arange(0, 360, 5.)
    for name, e in texts.items():
        g = grid(az, 0, FR, ['VV'], point(.18, .06, az), e, dict(rcs_linear_quantity='sigma_2d', rcs_log_unit='dBke') if '2-D' in name else {}); p = str(d/f'{name}.csv')
        try: write_flat_csv(g, p, include_phase=True); c = load_flat_csv(p)
        except Exception as x: print(name, type(x).__name__, str(x)[:200]); continue
        print(f'{name}: time and range law before {plot_phase_conventions(g)}, from the CSV {plot_phase_conventions(c)} | frame before {source_frame(g)}, from the CSV {source_frame(c)} | point in ISAR before {peak(g)[:2]}, from the CSV {peak(c)[:2]} | basis before {g.extra.get("polarization_basis")}, after {(c.extra or {}).get("polarization_basis") or (c.units or {}).get("polarization_basis")}')


for n in sys.argv[1:]:
    print(f'--- finding {n}', flush=True)
    try: globals()['f'+n]()
    except Exception: traceback.print_exc()
