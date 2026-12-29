"""Zero-ohm and block-boundary regression at the actual production chunk size."""
from pathlib import Path
import sys
import json
import csv
from tempfile import TemporaryDirectory
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'R4'))
from spheres import sphere, write_stl, estimate_body_from_mesh, RcsGrid
import numpy as np
from GRIM_Backend.tests.test_assembly_features import box
from score import standard, check

FREQ = np.linspace(1,10,1001)
AZ = np.arange(0.,360.,15.)


def solve(mesh, band, table):
    result = estimate_body_from_mesh(mesh,units='meters',output_grim=mesh.with_suffix('.grim'),
                   coating=table,frequencies_ghz=band,azimuths_deg=AZ,elevations_deg=[0.])
    with np.load(result['output'],allow_pickle=False) as archive:
        np.testing.assert_array_equal(archive["azimuths"],AZ)
        np.testing.assert_allclose(archive["frequencies"],band,atol=1e-12,rtol=0)
        np.testing.assert_array_equal(archive["polarizations"],["VV","HH","VH"])
        z = archive['rcs_complex'][:,0]
    grid = RcsGrid.load(result['output'])
    if not np.isfinite(z).all():
        raise ArithmeticError('nonfinite complex sample')
    return z,np.asarray(grid.rcs_power[:,0,:,:2],float)


def compare(a,b):
    delta = abs(a-b)
    j = np.unravel_index(np.argmax(delta),delta.shape)
    return dict(complex_samples=delta.size,not_identical=int(np.count_nonzero(delta)),
                max_absolute=float(delta[j]),above_1e_minus_12=int(np.sum(delta>1e-12)),
                worst_index=list(map(int,j)) if delta.max() else None)


def run(tmp):
    table = tmp/'zero.csv'
    table.write_text('frequency_hz,resistance_ohm,reactance_ohm\n1e9,0,0\n1e10,0,0\n')
    summary = {}
    for label,tri in [('sphere',sphere(16,25)),('cube',box((.05,.05,.05)))]:
        path = tmp/(label+'.stl')
        write_stl(path,tri)
        bare,_ = solve(path,FREQ,None)
        zero,power = solve(path,FREQ,table)
        parts = [solve(path,x,table)[0] for x in np.split(FREQ,[499,998])]
        alone = np.concatenate(parts,axis=1)
        summary[label] = dict(faces=len(tri),zero_vs_bare=compare(zero,bare),
                              one_vs_three_calls=compare(zero,alone))
        print(label,summary[label],flush=True)
        if label=='sphere':
            levels = 10*np.log10(power)
    exact = np.array([standard(25,f) for f in FREQ])
    spot = [0,1,498,499,500,501,997,998,999,1000]
    numerical = max(abs(exact[k]-check(25,float(FREQ[k]))) for k in spot)
    summary["reference_check_max_dB"] = numerical
    err = levels-exact[None,:,None]
    if not np.isfinite(err).all():
        raise ArithmeticError('invalid level')
    depth = exact.max()-exact
    summary["3dB"] = {}
    for i,pol in enumerate(['VV','HH']):
        a = abs(err[:,:,i])
        at = np.unravel_index(a.argmax(),a.shape)
        summary["3dB"][pol]=dict(total=a.size,miss=int((a>3).sum()),max_signed_dB=err[at+(i,)],
                         az=float(AZ[at[0]]),GHz=FREQ[at[1]],peak_depth_dB=depth[at[1]],
                         reference=exact[at[1]],level=levels[at+(i,)])
    with (HERE/'sweep.csv').open('w',newline='') as stream:
        w = csv.writer(stream,lineterminator='\n')
        w.writerow(['GHz','Mie_dBsm','below_peak_dB','VV_misses_of_24','HH_misses_of_24',
                    'min_signed_error_dB','max_signed_error_dB'])
        for i,f in enumerate(FREQ):
            w.writerow([f'{f:.3f}',exact[i],depth[i],*np.sum(abs(err[:,i])>3,axis=0),
                        err[:,i].min(),err[:,i].max()])
    with (HERE/'boundary.csv').open('w',newline='') as stream:
        w=csv.writer(stream,lineterminator='\n')
        w.writerow(['entry','GHz','az_deg','el_deg','pol','Mie_dBsm','PO_zero_dBsm','delta_dB','below_peak_dB'])
        for i in spot:
            for j,az in enumerate(AZ):
                for k,p in enumerate(['VV','HH']):
                    w.writerow([i+1,FREQ[i],az,0,p,exact[i],levels[j,i,k],err[j,i,k],depth[i]])
    print(summary['3dB'])
    (HERE/'results.json').write_text(json.dumps(summary,indent=2)+'\n')
    return levels,exact,err


if __name__=='__main__':
    with TemporaryDirectory() as root:
        from plot_batch import draw
        levels, exact, _ = run(Path(root))
        draw(AZ,FREQ,levels,exact)
