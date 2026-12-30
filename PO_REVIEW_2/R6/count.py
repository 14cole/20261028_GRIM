"""Count controls. Derive the input from the pinned calibration fixture by exact source checks."""
from run import *
def generate(core):
    with tempfile.TemporaryDirectory() as d:
        work=Path(d)
        for name in ['independent.py','cyclic.py','start.py','runpo.py']:
            shutil.copy(core/name,work/name)
        model=(core/'models.py').read_text()
        for a,b in [("np.arange(12,-32,-4)","np.array([8,0,-8,-16,-20,-24,-28])"),
                    ('i,11,1,3','i,7,1,3'),('range(0,16,4)','indices'),
                    ('range(16)','range(20)'),('%16','%20'),('np.pi/8','np.pi/10')]:
            assert a in model
            model=model.replace(a,b)
        (work/'models.py').write_text(model)
        sys.path[:0]=[d,str(ROOT),str(ROOT/'tools/GHOST')]
        subprocess.run(['g++','-O3','-std=c++17','-fPIC','-shared',str(core/'kernel.cpp'),
                        '-o',str(work/'kernel.so')],check=True)
        import models,independent
        from runpo import stl,m
        for count in range(10):
            models.indices=[20*i//count for i in range(count)]
            t=models.model('four',1)
            stl(work/'case.stl',t)
            args=dict(units='meters',output_grim=work/f'case{count}.grim',frequencies_ghz=[1.],
                      azimuths_deg=AZ,elevations_deg=[0.])
            info=m.estimate_body_from_mesh(work/'case.stl',**args)
            with np.load(info['output']) as z:
                po=z['rcs_complex'][:,0,0,:2]
                np.testing.assert_allclose(z['azimuths'],AZ)
            ref=[independent.solve(models.model('four',n),AZ,[0],1.)[:,0,:2] for n in [1,2]]
            out=np.stack([po,*ref])
            assert np.isfinite(out).all()
            np.save(HERE/f'count{count}.npy',out)
            print('count',count,len(t),flush=True)
if __name__=='__main__': generate(Path(sys.argv[1]))
