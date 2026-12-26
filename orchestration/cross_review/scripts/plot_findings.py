"""The findings of the reviewer of Plotting and ISAR that need no window, repeated: plot_findings.py NUMBER..."""
import os, sys, tempfile, time, traceback, warnings
from pathlib import Path
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.constants import SENTRI_FAR_FIELD_METADATA, CONIC_VH_BASIS_CONVENTION
try: from GRIM_Backend.isar.source_frame import source_frame
except ImportError: source_frame = lambda *a, **k: 'no body frames in this version'
from GRIM_Backend.plotting.modes.isar_mode import form_isar
S, C = dict(SENTRI_FAR_FIELD_METADATA), 299792458.
U = dict(azimuth='deg', elevation='deg', frequency='GHz')
d = Path(tempfile.mkdtemp())


def grid(az, el, fr, pol, field, extra=None, units=None, **k):
    az, el, fr = (np.atleast_1d(np.asarray(v, float)) for v in (az, el, fr))
    return RcsGrid(az, el, fr, list(pol), np.asarray(field).reshape(len(az), len(el), len(fr), len(pol)), units=dict(U, **(units or {})), extra=extra or {}, **k)


FR = np.linspace(8, 12, 33); AZ = np.arange(0, 360, 2.)
def point(x, y, az=AZ, fr=FR, sign=1): a = np.radians(az)[:, None]; return np.exp(sign*4j*np.pi*fr[None]*1e9*(x*np.cos(a)+y*np.sin(a))/C)
def peak(g, **k):
    o = dict(aperture_mode='coherent', reconstruction='backprojection', scene_half_extent_m=(.32, .32), length_unit='m'); o.update(k)
    b = form_isar(g, **o)[0][0]; m = np.asarray(b['magnitude']); i, j = np.unravel_index(np.argmax(m), m.shape)
    return round(float(b['x_range'][i]), 4), round(float(b['y_range'][j]), 4), round(float(m.max()), 4), source_frame(g)


def f1():
    g = grid([0,90,180,270], 0, 10, ['VV','VH','HV','HH'], np.ones((4,1,1,4), complex), dict(polarization_basis='earth V/H'))
    r = g.coherent_divide(g); print('ratio, then to conic:', np.round(np.asarray(r.convert_wedge_to_conic().rcs)[0,0,0], 6)); print('  history:', str(r.convert_wedge_to_conic().history)[-330:])
    w = g.convert_wedge_to_conic(); print('to conic, then ratio:', np.round(np.asarray(w.coherent_divide(w).rcs)[0,0,0], 6))
    # and the ratio of two different files in the same basis
    h = grid([0,90,180,270], 0, 10, ['VV','VH','HV','HH'], 2j*np.ones((4,1,1,4)), dict(polarization_basis='earth V/H'))
    print('ratio of 2j to 1, then to conic:', np.round(np.asarray(h.coherent_divide(g).convert_wedge_to_conic().rcs)[0,0,0], 6))


def f2():
    g = grid(AZ, 0, FR, ['VH'], point(.18, .06), S); r = grid(AZ, 0, FR, ['VH'], np.ones((len(AZ), len(FR)), complex), S)
    q = g.range_calibrate(r, r, 0.); print('sample difference', abs(np.asarray(q.rcs)-np.asarray(g.rcs)).max(), '| before', peak(g), '| after Range Cal', peak(q))
    print('  phase_reference now:', q.extra.get('phase_reference')); 
    p = grid(AZ, 0, FR, ['VH'], point(.18, .06), dict(time_convention='exp(+jwt)')); print('  a file without any declaration of the frame:', peak(p), 'after', peak(p.range_calibrate(p.__class__(p.azimuths,p.elevations,p.frequencies,p.polarizations,np.ones(p.shape,complex),units=dict(U),extra=dict(time_convention='exp(+jwt)')), grid(AZ,0,FR,['VH'],np.ones((len(AZ),len(FR)),complex),dict(time_convention='exp(+jwt)')), 0.)))


def f3():
    a = grid(AZ, 0, FR, ['VH'], point(.18, .06), S); b = grid(AZ, 0, FR, ['VH'], point(.18, .06), dict(polarization_basis='earth V/H', phase_reference='drawing origin (0,0,0), exp(+jwt), monostatic exp(+2jk d.r)'))
    print('alone', peak(a), peak(b)); print('coherent +', peak(a.coherent_add(b)), '| merged by coherent mean', peak(RcsGrid.stitch_many(a, b, policy='coherent-mean')), '| two of the same', peak(a.coherent_add(a)))
    # a file of a real run of the PO solver beside a SENTRi file, and a vehicle of Assembly
    sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
    from tests.test_assembly_features import write_stl, box
    from ghost_backend.assembly import mesh_estimate as m
    write_stl(d/'b.stl', np.asarray(box(), float)*.3 + [.18, .06, 0])
    m.estimate_body_from_mesh(mesh=str(d/'b.stl'), units='meters', frequencies_ghz=tuple(FR), azimuths_deg=tuple(AZ), elevations_deg=(0.,), output_grim=str(d/'b.grim'), bounces=1)
    p = RcsGrid.load(str(d/'b.grim')); print('PO result declares:', p.extra.get('phase_reference'), '| frame', source_frame(p), '| basis', p.extra.get('polarization_basis'))
    s = grid(p.azimuths, 0, p.frequencies, ['VV','HH','VH'], np.asarray(p.rcs), S); print('the same fields as a SENTRi file:', source_frame(s), peak(s), ' PO', peak(p))
    for name, z in (('SENTRi + PO', lambda: s.coherent_add(p)), ('PO + SENTRi', lambda: p.coherent_add(s)), ('SENTRi - PO/2', lambda: s.coherent_subtract(p.coherent_divide(p) if False else p)), ('Join', lambda: RcsGrid.stitch_many(s, p, policy='coherent-mean')), ('Overlap', lambda: RcsGrid.overlap_many(s, p)[0])):
        try: q = z(); print(f'  {name}: frame', source_frame(q), peak(q) if name != 'SENTRi - PO/2' else '')
        except Exception as e: print(f'  {name}: {type(e).__name__}: {str(e)[:200]}')


def f4():
    az = np.arange(0, 361, 5.); f = np.ones((len(az), len(FR)), complex); f[-1] = 73
    g = grid(az, 0, FR, ['VH'], f, S); plain = grid(az, 0, FR, ['VH'], f, {})
    for n, x in (('declared frame', g), ('no frame', plain)): print(n, 'default center', peak(x), '| center 0', peak(x, aperture_center_degrees=0.), '| center 90', peak(x, aperture_center_degrees=90.))
    r = np.radians(az); r[-1] = 6.283185
    for n, e in (('declared frame', S), ('no frame', {})):
        g = RcsGrid(r, [0.], FR, ['VH'], f.reshape(len(az),1,len(FR),1), units=dict(U, azimuth='rad'), extra=dict(e)); print('radians,', n, 'default', peak(g), '| center 0', peak(g, aperture_center_degrees=0.))
    f = point(.18,.06,az); g = grid(az, 0, FR, ['VH'], f, S); print('with equal first and last look:', peak(g), peak(g, aperture_center_degrees=0.))


def f7():
    from GRIM_Backend.isar import artifacts, comparison
    print([n for n in dir(artifacts) if not n.startswith('_')][:40])


def f8():
    a = grid([0,90,180,270,360], 0, 9, ['HH'], [np.nan,1,1,1,2]); b = grid([-180,-90,0,90], 0, 9, ['HH'], [1,1,2,1])
    print('Overlap', [np.round(x.azimuths,3).tolist() for x in RcsGrid.overlap_many(a, b)])
    q = a.align_to(b, 'intersect'); print('Align', q.azimuths, np.asarray(q.rcs).ravel())
    c = grid([0,90,180,270,360][::-1], 0, 9, ['HH'], [2,1,1,1,np.nan]); print('other order', c.align_to(b, 'intersect').azimuths, np.asarray(c.align_to(b,'intersect').rcs).ravel())


def f9():
    g = grid(np.arange(100.), 0, 10, ['VV'], np.arange(1., 101)); wrong = []
    for p in range(1, 100):
        r = float(np.asarray(g.statistics_dataset(f'p{p}', axes=('azimuth',)).rcs_power).ravel()[0]); wrong += [(p, r, p)] if abs(r - p) > 1e-6*p else []   # real samples are taken as power
    print('of 99 whole percentiles of 100 samples wrong:', wrong)
    from GRIM_Backend.datasets.reduction_workspace import rank_in_place
    n_wrong = {n: [p for p in range(1, 100) if rank_in_place(np.arange(1., n+1), 'percentile', p) != -(-p*n//100)] for n in (20, 25, 50, 100, 200, 360, 361, 720, 1000, 3600)}; print('rank_in_place, by number of samples:', {k: v for k, v in n_wrong.items()})
    print('numpy itself:', [p for p in range(1, 100) if np.percentile(np.arange(1., 101), p, method='inverted_cdf') != p], [p for p in range(1,100) if np.quantile(np.arange(1.,101), p/100, method='inverted_cdf') != p])


def f11():
    from GRIM_Backend.datasets.transforms import convert_extrusion, offset_db
    for p, L, back in ((1e-40, 100., True), (1e35, .001, True), (1e-10, 1., True)):
        g = RcsGrid([0.], [0.], [10.], ['VV'], None, rcs_power=np.full((1,1,1,1), p, np.float32), units=dict(U, rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'))
        k = convert_extrusion(g, to='dbke', length_m=L); v = float(k.power.ravel()[0]); want = p*np.pi/(L*L)/ (2*np.pi*10e9/C) if False else None
        print(p, L, '->', v, k.power.dtype, '-> back', float(convert_extrusion(k, to='dbsm', length_m=L).power.ravel()[0]), '| formula', p*(C/10e9)/(2*L*L))
    g = RcsGrid([0.], [0.], [10.], ['VV'], None, rcs_power=np.full((1,1,1,1), 1e-20, np.float32), units=dict(U)); print('offset +400 dB:', float(offset_db(g, 400.).power.ravel()[0]), offset_db(g, 400.).power.dtype)


def f12():
    from GRIM_Backend.io.csv import write_flat_csv
    from GRIM_Backend.io.loaders import load_flat_csv
    from GRIM_Backend.plotting.modes.range_freq_mode import SelectedSweeps, range_frequency_map
    def read(g):
        s = SelectedSweeps(g, ([0], [0], list(range(len(g.frequencies))), [0])); r, _, p = range_frequency_map(s, g.frequencies*1e9, width=33, window='Hanning'); return round(float(r[np.argmax(p[0])]), 4), s.metadata_notes
    f = np.exp(4j*np.pi*FR*1e9*.3/C)
    for name, e, v in (('+jwt, exp(+j2kR)', dict(time_convention='exp(+jwt)', range_phase_convention='exp(+j2kR)'), f), ('usual law', dict(time_convention='exp(+jwt)', range_phase_convention='exp(-j2kR)'), f.conj()), ('-jwt, usual', dict(time_convention='exp(-jwt)', range_phase_convention='exp(+j2kR)'), f)):
        g = grid([0], 0, FR, ['VV'], v, e); write_flat_csv(g, str(d/'x.csv'), include_phase=True); c = load_flat_csv(str(d/'x.csv')); g.save(str(d/'x.grim')); n = RcsGrid.load(str(d/'x.grim'))
        print(name, '| as made', read(g), '| .grim', read(n)[0], '| CSV', read(c), '| kept in the CSV:', {k: c.extra.get(k) for k in ('time_convention', 'range_phase_convention', 'phase_reference')})


def f13():
    from GRIM_Backend.plotting.modes.az_vs_range_mode import _range_convention
    from GRIM_Backend.plotting.modes.isar_mode import _isar_preflight_error
    from GRIM_Backend.plotting.modes.range_freq_mode import SelectedSweeps, range_frequency_map
    f = np.exp(4j*np.pi*FR*1e9*.3/C)
    for t in ('+', '-'):
        for r in ('-', '+'):
            v = f if r == '+' else f.conj(); g = grid([0], 0, FR, ['VV'], v, dict(time_convention=f'exp({t}jwt)', range_phase_convention=f'exp({r}j2kR)')); notes, isar = [], []
            time_sign = _range_convention(g, notes=notes); _isar_preflight_error(g, notes_out=isar)
            x = v.conj() if time_sign == '-jwt' else v; n = 4096; R = np.fft.fftshift(np.fft.fftfreq(n, d=np.mean(np.diff(FR))*1e9))*C/2; k = R[np.argmax(abs(np.fft.fftshift(np.fft.ifft(x*np.hanning(33), n))))]
            s = SelectedSweeps(g, ([0], [0], list(range(33)), [0])); rr, _, p = range_frequency_map(s, FR*1e9, width=33, window='Hanning')
            print(f'exp({t}jwt), exp({r}j2kR), target at +0.3 m: Azimuth vs. Downrange shows {k:+.3f}, Range-Freq {rr[np.argmax(p[0])]:+.3f} | note on range: {bool(notes)} | note of ISAR: {any("mirrored" in str(q) for q in isar)}')


def f14():
    for name, e in (('SENTRi', S), ('drawing', dict(polarization_basis='earth V/H', phase_reference='drawing origin (0,0,0), exp(+jwt), monostatic exp(+2jk d.r)'))):
        g = grid([0.], [-5,0,5], FR, ['VV'], np.ones((1,3,len(FR)), complex), e); q = g.swap_elevation_azimuth(); print(name, 'before', source_frame(g), 'after the swap', source_frame(q), '| azimuths', q.azimuths, '| history', str(q.history)[-120:])


for n in sys.argv[1:]:
    print(f'--- finding {n}', flush=True)
    try:
        with warnings.catch_warnings(): warnings.simplefilter('ignore'); globals()['f'+n]()
    except Exception: traceback.print_exc()
