"""Austin IIIA data at their actual frequencies and full angular resolution."""
import sys,os,resource,time
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile
import numpy as np
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]
sys.path.insert(0,str(BASE/'PO_REVIEW_2/R5'))
import almond
AZ=np.arange(721)*.25
def measurements():
    from sources import FILES
    path=HERE/'IIIA.zip'
    assert sha256(path.read_bytes()).hexdigest()==FILES['IIIA'][1]
    assert (HERE/'AUSTIN_LICENSE.txt').read_bytes()==(BASE/'PO_REVIEW_2/R5/AUSTIN_LICENSE.txt').read_bytes()
    out={}
    with ZipFile(path) as archive:
        for model in [1,2]:
            for idx in [1,2,3]:
                parts=[]
                for pol in ('V','H'):
                    a=np.loadtxt(archive.open(f'meas.m{model}_rcs.III.A.s1.fx{idx}.{pol}.txt'))
                    np.testing.assert_array_equal(a[:,2],AZ)
                    assert np.all(a[:,1]==90) and np.ptp(a[:,0])==0
                    parts.append(a[:,3])
                out[model,model*a[0,0]/1e9]=np.stack(parts,axis=-1)
    assert len(out)==6
    return out
if __name__=='__main__':
    print(list(measurements()),flush=True)
    src=Path(os.environ['GRIM_ROOT']).resolve()
    sys.path[:0]=[str(src),str(src/'tools/GHOST'),str(BASE/'PO_REVIEW_5/R6')]
    import tab
    freq=[3.5,5.125,5.15,7.]
    with tab.tempfile.TemporaryDirectory() as d:
        mesh=Path(d)/'almond.stl'
        tab.stl(mesh,almond.almond(64,36))
        start,cpu=time.perf_counter(),time.process_time()
        kw=dict(units='meters',output_grim=mesh.with_suffix('.grim'),frequencies_ghz=freq,
                    azimuths_deg=AZ,elevations_deg=[0.])
        meta=tab.m.estimate_body_from_mesh(mesh,**kw)
        with np.load(meta['output']) as p:
            np.savez_compressed(HERE/'po.npz',frequency=freq,amp=p['rcs_complex'][:,0,:,:2],
                     cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,
                     peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
        try:
            tab.m.estimate_body_from_mesh(mesh,round_body=True,**kw)
        except ValueError as exc:
            assert 'no' in str(exc) and 'round body' in str(exc)
            print(exc)
        else:raise AssertionError('Check applicability')
