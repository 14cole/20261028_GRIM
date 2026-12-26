"""Findings 1, 7, 8 and 10 of the reviewer of Plotting, with the right calls: plot_findings2.py NUMBER..."""
import os, sys, tempfile, warnings, traceback
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'plot_findings.py')).read()
exec(src.split('def f1():')[0])


def f1():
    from GRIM_Backend.datasets.transforms import coherent_divide
    pol = ['VV','VH','HV','HH']
    g = grid([0,90,180,270], 0, 10, pol, np.ones((4,1,1,4), complex), dict(polarization_basis='earth V/H'))
    h = grid([0,90,180,270], 0, 10, pol, 2j*np.ones((4,1,1,4)), dict(polarization_basis='earth V/H'))
    for name, a, b in (('one by itself', g, g), ('two files', h, g)):
        r = coherent_divide(a, b); q = r.convert_wedge_to_conic(); print(name, '| ratio', np.round(np.asarray(r.rcs)[0,0,0], 6), '| then to conic', np.round(np.asarray(q.rcs)[0,0,0], 6), '| the other order', np.round(np.asarray(coherent_divide(a.convert_wedge_to_conic(), b.convert_wedge_to_conic()).rcs)[0,0,0], 6))
        print('   quantity', r.linear_quantity(), '| basis of the ratio', r.extra.get('polarization_basis'), '| history:', str(q.history)[-260:].replace('\n', ' / '))


def f7():
    from GRIM_Backend.scripting import api
    from GRIM_Backend.isar import artifact, comparison
    print([n for n in dir(artifact) if 'load' in n or 'save' in n or 'write' in n])
    az, fr = np.linspace(-5, 5, 41), np.linspace(8, 12, 41); a = np.radians(az)[:, None]
    f = np.exp(4j*np.pi*fr[None]*1e9*(.18*np.cos(a)+.09*np.sin(a))/C)
    def formed(field, law, basis=CONIC_VH_BASIS_CONVENTION, **k):
        g = grid(az, 0, fr, ['HV'], field, dict(time_convention='exp(+jwt)', polarization_basis=basis, range_phase_convention=law)); o = dict(reconstruction='fast', window='Hanning', retain_complex=True, length_unit='m'); o.update(k)
        r = form_isar(g, **o); p = str(d/f'{len(os.listdir(d))}.npz')
        out = artifact.save_artifact(p, r, g, o) if False else None
        return g, r
    import inspect
    for n in dir(artifact):
        if n.startswith(('save', 'write', 'load', 'export')): print(n, inspect.signature(getattr(artifact, n)))


def f10():
    from GRIM_Backend.plotting import distribution_analysis as da
    import inspect
    print(inspect.signature(da.groups), inspect.signature(da.population), inspect.signature(da.prepare_curve))
    for last in (2*np.pi, 6.283185, 6.28319):
        a = np.linspace(0, 2*np.pi, 73); a[-1] = last; g = RcsGrid(a, [0.], [10.], ['VV'], np.ones((73,1,1,1), complex), units=dict(U, azimuth='rad'))
        sel = (np.arange(73), np.array([0]), np.array([0]), np.array([0])); c = dict(grouping='sector', sector_width_deg=30., weighting='samples', band_count=1)
        counts = [da.population(g, s, scale='linear', weighting='samples', azimuth_arc=True)['counts']['selected'] for s, _n in da.groups(g, g, sel, c, azimuths=a, frequencies=np.array([10.]))]
        print('closing look at', last, 'ungrouped', da.population(g, sel, scale='linear', weighting='samples')['counts']['selected'], 'grouped', sum(counts), counts)


for n in sys.argv[1:]:
    print(f'--- finding {n}', flush=True)
    try:
        with warnings.catch_warnings(): warnings.simplefilter('ignore'); globals()['f'+n]()
    except Exception: traceback.print_exc()
