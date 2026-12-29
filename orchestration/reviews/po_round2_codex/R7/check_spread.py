"""Fixed negative control for a confidence claim, using ideal spheres only."""
import sys
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'R4'))
from spheres import sphere, write_stl, estimate_body_from_mesh, RcsGrid
from score import standard, check
import numpy as np

RADII_MM = [6,17,43,74]
F = np.array([1.5, 3.5, 5.5, 9.5])
A = np.arange(0.,360.,15.)
E = [0.,21.]


def measure(tmp,mm,n):
    mesh = tmp/f's_{mm}_{n}.stl'
    write_stl(mesh,sphere(n,mm))
    az = np.sort(np.r_[A,A+1])
    freq = np.sort(np.r_[F,F*1.01])
    res = estimate_body_from_mesh(mesh, units="meters",output_grim=mesh.with_suffix(".grim"),
                                   azimuths_deg=az,elevations_deg=E,frequencies_ghz=freq)
    grid = RcsGrid.load(res["output"])
    for arc,samples in zip([grid.azimuths,grid.elevations,grid.frequencies,grid.polarizations[:2]],
                           [az,E,freq,['VV','HH']]):
        np.testing.assert_array_equal(arc,samples)
    db = 10*np.log10(np.asarray(grid.rcs_power[:,:,:,:2],float))
    if not np.isfinite(db).all():
        raise ValueError('Invalid data')
    return db


def save(name,rows):
    with (HERE/name).open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def audit(folder):
    scored=[]
    for mm in RADII_MM:
        coarse,fine = (measure(folder,mm,n) for n in (16,32))
        x = fine[::2,:,::2]
        dm = abs(x-coarse[::2,:,::2])
        da = abs(x-fine[1::2,:,::2])
        df = abs(x-fine[::2,:,1::2])
        truth = np.array([standard(mm,f) for f in F])
        if max(abs(t-check(mm,float(f))) for t,f in zip(truth,F))>=1e-9:
            raise ArithmeticError('Mie reference')
        for i,j,k,h in np.ndindex(x.shape):
            at = (i,j,k,h)
            scored.append(dict(radius_mm=mm,GHz=F[k],az_deg=A[i],el_deg=E[j],pol=['VV','HH'][h],
                               Mie_dBsm=truth[k],below_peak_dB=truth.max()-truth[k],
                               PO_dBsm=x[at],delta_dB=x[at]-truth[k],mesh_dB=dm[at],
                               angle_dB=da[at],frequency_dB=df[at],maximum_dB=max(dm[at],da[at],df[at])))
    save("looks.csv",scored)
    summary=[]
    for pol in ['VV','HH']:
        rows=[r for r in scored if r['pol']==pol]
        outside=np.array([abs(r['delta_dB'])>3 for r in rows])
        for key in ['mesh_dB','angle_dB','frequency_dB','maximum_dB']:
            spread=np.array([r[key] for r in rows])
            for threshold in [.1,.5,1,3]:
                flag=spread>threshold
                summary.append(dict(pol=pol,test=key,threshold_dB=threshold,hits=sum(flag&outside),
                               misses=sum(~flag&outside),false_alarms=sum(flag&~outside),correct_clear=sum(~flag&~outside)))
    save("summary.csv",summary)
    from graph import draw
    draw(scored)


if __name__=='__main__':
    with TemporaryDirectory() as tmp:
        audit(Path(tmp))
