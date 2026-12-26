"""Finding 7: two saved images whose files declare opposite laws of range are compared as if they belonged together."""
import os, sys, tempfile, warnings
warnings.simplefilter('ignore')
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'plot_findings.py')).read().split('def f1():')[0])
from GRIM_Backend.isar.comparison import compare_images, hydrate_band
from GRIM_Backend.isar.artifact import save_isar_artifact, load_isar_artifact
import GRIM_Backend.tests.test_isar_formation as t
az, fr = np.linspace(-5, 5, 41), np.linspace(8, 12, 41); a = np.radians(az)[:, None]; f = np.exp(4j*np.pi*fr[None]*1e9*(.18*np.cos(a)+.09*np.sin(a))/C)


def formed(field, law, basis=CONIC_VH_BASIS_CONVENTION, time='exp(+jwt)'):
    e = dict(time_convention=time, polarization_basis=basis); e.update({'range_phase_convention': law} if law else {})
    g = grid(az, 0, fr, ['HV'], field, e); band = form_isar(g, reconstruction='fast', window='Hanning', retain_complex=True, length_unit='m')[0][0]
    m = t.build_isar_manifest(g, dict(bands=[list(range(41))], freq_indices_sorted=list(range(41)), freq_hz=fr*1e9, elev_idx=0, pol_idx=0, elevation_deg=0., recon='fast', window_name='Hanning', unit_name='m', flip_x=False, flip_y=False), [band], 0.)
    p = str(d/f'i{len(list(d.iterdir()))}.isar.npz'); save_isar_artifact(p, [band], m); m, b = load_isar_artifact(p); b = hydrate_band(b[0], m)
    x = np.asarray(b['magnitude']); i, j = np.unravel_index(np.argmax(x), x.shape); print('   ', law, 'peak at', round(float(b['x_range'][i]), 3), round(float(b['y_range'][j]), 3), '| declared in the file:', m['source']['metadata'].get('range_phase_convention'), '| contract:', b['image_contract'].get('phase_convention'), '| notes', [n[:90] for n in b['isar_metadata_notes'] if 'mirror' in n])
    return m, b


for name, one, two in (('opposite laws, one point', (f.conj(), 'exp(-j2kR)'), (f, 'exp(+j2kR)')), ('the same law, twice the level', (2*f.conj(), 'exp(-j2kR)'), (f.conj(), 'exp(-j2kR)')), ('one without a law', (f.conj(), 'exp(-j2kR)'), (f.conj(), None))):
    print(name)
    try:
        r = compare_images(*formed(*one), *formed(*two)); print('   compared: difference up to', round(float(np.nanmax(abs(r['delta_db']))), 2), 'dB, median', round(float(np.nanmedian(r['delta_db'])), 3), 'notes', r['notes'])
    except ValueError as e: print('   refused:', e)
