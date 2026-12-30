"""Does a zero in one frequency change other frequencies through a shared edge table?"""
from joint import box, m, HERE, np, patch, options, Path, TemporaryDirectory, csv
from GRIM_Backend.tests.test_assembly_features import write_stl

AZ = np.array([0., .001, .01, .02, .05, .1, 1., 20., 40., 60., 89.99, 90.])
EL = [0., 15.]
F = np.linspace(1., 10., 501)
header = "frequency_hz,resistance_ohm,reactance_ohm\n"


def run(tmp, name, z, limit=500):
    mesh = tmp/'box.stl'
    coat = tmp/'skin.csv' if z is not None else None
    if coat:
        coat.write_text(header+''.join(f'{h*1e9:.15g},{r},{x}\n' for h,(r,x) in zip([1.,F[1],10.],z)))
    with patch.object(options,"fresh_cpu_budget",return_value=1), patch.object(m,'_FREQUENCIES_AT_ONCE',limit):
        info = m.estimate_body_from_mesh(mesh, units='m', coating=coat, output_grim=tmp/f'{name}.grim',
                     frequencies_ghz=F, azimuths_deg=AZ, elevations_deg=EL, bounces=1)
    with np.load(info['output']) as f:
        y = f['rcs_complex'][...,:2]
        np.testing.assert_allclose(f['frequencies'],F)
        assert np.isfinite(y).all()
        print(name,y.shape,flush=True)
        return y


if __name__=='__main__':
    with TemporaryDirectory() as temp:
        tmp=Path(temp)
        write_stl(tmp/'box.stl', box((0,0,0),(.19,.14,.06)))
        metal=(0,0)
        medium=(100,80)
        mixed=[metal,medium,medium]
        result = {name:run(tmp,name,z,n) for name,z,n in [
            ('bare',None,500),('zero',[metal]*3,500),('fixed',[medium]*3,500),
            ('mixed',mixed,500),('whole',mixed,501),('single',[medium]*3,501)]}
    np.savez_compressed(HERE/'batch.npz',**result)
