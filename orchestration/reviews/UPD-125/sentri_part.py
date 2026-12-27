"""UPD-125: what the build says about a 3-D part in place that comes from SENTRi, in the ways a user gets there.

    PYTHONPATH=orchestration/checks python sentri_part.py CHECKOUT OUT"""
import sys
from pathlib import Path

probe = Path(__file__).resolve().parents[2] / 'checks/probes/probe_assembly.py'
exec(compile(probe.read_text(encoding='utf-8').split("with p.step('write the parts')")[0], str(probe), 'exec'))
from GRIM_Backend.datasets.transforms import translate_phase_center

GHZ_, INCH_ = np.array([1., 2.]), .0254


def table(name, extra):
    """SENTRi's far field of a point on the nose, +y, with or without a small one beside it."""
    phi, theta = np.arange(0., 361., 5.), np.arange(0., 181., 5.)
    a, t = np.meshgrid(np.radians(phi), np.radians(theta), indexing='ij')
    look = np.stack([np.sin(t) * np.cos(a), np.sin(t) * np.sin(a), np.cos(t)], -1)
    blocks = []
    for ghz in GHZ_:
        k = 2 * np.pi * ghz / .299792458
        f = np.exp(2j * k * (look @ (0., .5, 0.))) + extra * .1 * np.exp(2j * k * (look @ (.1, .2, .05)))
        cells = [part for share in (1., 1., 1e-3, 1e-3) for part in (20 * np.log10(np.abs(f * share)), np.degrees(np.angle(f)))]
        blocks.append(np.column_stack([np.full(a.size, 1000 * ghz), np.degrees(t).ravel(), np.degrees(a).ravel()] + [each.ravel() for each in cells]))
    names = [f'rcs_{c}_dBsm,efield_phase_{c}_deg' for c in ('pp', 'tt', 'pt', 'tp')]
    np.savetxt(p.work / 'table.csv', np.concatenate(blocks), delimiter=',', header='freq_MHz,theta_deg,phi_deg,' + ','.join(names), comments='', fmt='%.17g')
    return RcsGrid.read_SENTRi(str(p.work / 'table.csv')).convert_sentri_elevation_to_grim()


write_stl('body.stl', deck_body())
clean, inlet = table('clean', 0), table('inlet', 1)
clean.save(str(p.work / 'body.grim'))
difference = inlet.coherent_subtract(clean)
difference.save(str(p.work / 'inlet_delta.grim'))
translate_phase_center(difference, x_m=.0254, y_m=0., z_m=0.).save(str(p.work / 'inlet_moved.grim'))
for name in ('inlet_delta', 'inlet_moved'):
    try:
        plan = workflow.prepare_feature_assembly(request(f'vehicle_{name}.grim', base_grim='body.grim', pieces=(dict(name='inlet', response=f'{name}.grim'),), nose_azimuth_deg=90.))
    except Exception as error:
        print(name, type(error).__name__, str(error)[:400])
        continue
    notes = {str(each) for each in plan.record_notes}
    print(name)
    for each in plan.validation_warnings:
        print('    ', 'note    ' if str(each) in notes else 'TO CHECK', str(each)[:260])
sys.stdout.flush()
from probe_kit import leave
leave(0)
