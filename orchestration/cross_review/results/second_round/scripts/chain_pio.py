"""A file that declares exp(-jwt): the same body in the plots before and after a PIO export and a PTM export from the window."""
from win import *
import csv, io, shutil
OUT = Path('out_pio').resolve(); shutil.rmtree(OUT, ignore_errors=True); OUT.mkdir()
from GRIM_Backend.datasets.grid import RcsGrid

def peak(row):
    """Range of the strongest return at three azimuths in Az. vs D.R."""
    W._activate_plot_tab('plotting') if False else None
    pick(row, pols='VV', el=0.); W._plot_az_vs_range(); wait(); out = []
    for ax in W.plot_figure.axes:
        for m in [*ax.images, *[c for c in ax.collections if hasattr(c, 'get_coordinates')]]:
            A = np.ma.filled(np.ma.asarray(m.get_array(), float), np.nan)
            if hasattr(m, 'get_coordinates'):
                c = m.get_coordinates(); x, y = c[0, :, 0], c[:, 0, 1]; A = A.reshape(len(y)-1, len(x)-1); x, y = (x[1:]+x[:-1])/2, (y[1:]+y[:-1])/2
            else:
                l, r, b, t = m.get_extent(); x = np.linspace(l, r, A.shape[1]*2+1)[1::2]; y = np.linspace(b, t, A.shape[0]*2+1)[1::2]
            if min(A.shape) < 5: continue
            out += [round(float(y[np.nanargmax(A[:, int(np.argmin(abs(x-a)))])]), 3) for a in (-20, 0, 20)]
            lab = ax.get_ylabel()
    return out, lab
# the metal/coated sphere's own file (exp(+jwt)); its twin from a program with exp(-jwt): conjugated samples and declared so
g = RcsGrid.load(str(FILES/'po_coated.grim'))
print(g.shape if hasattr(g, 'shape') else g.power.shape, {k: v for k, v in g.units.items() if 'conv' in k or 'phase' in k or 'domain' in k})
from GRIM_Backend.io import csv as gcsv
v = list(g.polarizations).index('VV'); el = 0
head = 'grim_csv_schema,azimuth,azimuth_unit,elevation,elevation_unit,frequency,frequency_unit,polarization,rcs_linear_quantity,rcs_log_unit,angular_coordinate_system,time_convention,phase_wrap,magnitude_power_linear,phase_deg'
from GRIM_Backend.io.csv import FLAT_CSV_SCHEMA
F = np.asarray(g.rcs)[:, el, :, v]
with open(OUT/'other_program.csv', 'w') as fh:
    fh.write(head+'\n')
    for i, a in enumerate(g.azimuths):
        for j, f in enumerate(g.frequencies):
            c = np.conj(F[i, j]); fh.write(f'{FLAT_CSV_SCHEMA},{a!r},deg,0.0,deg,{f!r},GHz,VV,sigma_3d,dBsm,conic,exp(-jwt),-180_180,{abs(c)**2!r},{np.degrees(np.angle(c))!r}\n'.replace('np.float64(', '').replace(')', '') .replace('exp(-jwt', 'exp(-jwt)'))
load(FILES/'po_coated.grim', OUT/'other_program.csv'); print(names(), ds(1).units.get('time_convention'), ds(1).extra.get('time_convention'))
print('GRIM file      ', peak(0)); print('exp(-jwt) table', peak(1)); print('  status:', say()[:300])
pick(1); p.inputs.append('Double'); n = len(p.dialogs)
try:
    p.files.append(str(OUT/'body.pio')); W._export_pio_selected(); p.pump(lambda: (OUT/'body.pio').exists(), what='pio'); wait()
except Exception as e: print('ERR', e)
print('PIO export says:', say()[:400], '| dialogs', p.dialogs[n:]); print(list(OUT.iterdir()))
load(OUT/'body.pio'); print(names()); print('after PIO      ', peak(2)); print('  status:', say()[:300]); print('   declared after:', ds(2).units.get('time_convention'), ds(2).extra.get('time_convention'), '| history', str(ds(2).history)[:300])
pick(1); n = len(p.dialogs); p.files.append(str(OUT/'body.ptm')); W._export_ptm_selected()
try: p.pump(lambda: any(x.suffix == '.ptm' for x in OUT.iterdir()), what='ptm', timeout=10)
except Exception as e: print('ERR', e)
wait(); print('PTM export says:', say()[:500], '| dialogs', p.dialogs[n:])
if (OUT/'body.ptm').exists(): load(OUT/'body.ptm'); print('after PTM      ', peak(3))
done()
