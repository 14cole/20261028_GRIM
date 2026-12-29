from setup_grid import np, grid, form, axes, peak, point, db, C, ar, request
from GRIM_Backend.isar.support import without_rounding
from GRIM_Backend.isar.source_frame import VEHICLE_FRAME


def seam():
    a = np.arange(0,361,2.)
    f = np.linspace(9e9,11e9,31)
    z = np.ones((len(a),len(f)),complex)
    z[0,5:-5] = np.nan
    z[-1,5:-5] = 100
    filled = z.copy()
    filled[0,5:-5] = 100
    for t in [z,filled]:
        for mode in ['coherent','composite']:
            b = form(grid(a,f,t),mode,window='Rectangular',half=(.07,.07),composite_side=32)
            print(mode,'peak',peak(b),'coverage', b['phase_coverage'],'holes in mask',
                  np.isnan(b['mask_inverse']['native_samples']).sum())
    print('expected coherent dB',db(filled[:-1].mean()))
    # A return at the seam that differs in the closing record.
    z[0] = 1
    z[-1] = 100
    for mode in ['coherent','composite']:
        for frame in [None,VEHICLE_FRAME]:
            b = form(grid(a,f,z,extra=dict(imaging_coordinate_convention=frame)),mode,window='Rectangular',
                     half=(.07,.07),composite_side=32)
            print(mode,frame,'peak',peak(b),'mask max',abs(b['mask_inverse']['native_samples']).max())


def ranges():
    # Fresh grid vs native nonuniform matched sum at the FFT peak.
    for first in (10,40):
        f = np.r_[0:first,first:101:2]*1e7+9e9
        a = np.arange(3.)
        R = 3.7
        z = np.tile(np.exp(-4j*np.pi*f*R/C), (len(a),1))
        p = ar.prepare_azimuth_range(request(grid(a,f,z))).items[0]
        j = p["display"][0].argmax()
        y = p["range_axis"][j]
        w = .5-.5*np.cos(2*np.pi*(f-f.min())/np.ptp(f))
        exact = db(np.average(z[0]*np.exp(4j*np.pi*f*y/C),weights=w))
        print("split",first,"peak m, dB, native at pixel dB, scallop",y,p["display"][0,j],exact,p["range_scalloping_loss_db"])
    for name, f in [
            ('uniform',np.arange(101.)),
            ('gap', np.r_[0:35,65:101]),
            ('uneven',np.r_[0:40,40:102:2]),
            ('interleaved',np.sort(np.r_[np.arange(0,100,2),np.arange(.5,100,2)])),
            ('alternating',np.sort(np.r_[np.arange(0,120,3),np.arange(1,120,3)])),
            ('rounded',np.round(np.linspace(0,120,81))),
            ('jitter',np.arange(101.)+.18*np.sin(np.arange(101.)*1.3))]:
        f = f*1e7 + 9e9
        a = np.arange(3.)
        print(name,'max moved MHz',max(abs(f-without_rounding(f)[0]))/1e6)
        for R in [0., 2.9, 3.5, 6.]:
            z = np.tile(np.exp(-4j*np.pi*f*R/C), (len(a),1))
            b = ar.prepare_azimuth_range(request(grid(a,f,z))).items[0]
            y = b['range_axis']
            j = b['display'][0].argmax()
            print('true',R,'m, got m,dB',round(y[j],5),round(b['display'][0,j].item(),5),
                  'limit m',round(abs(y[0]),4),'scallop',round(b['range_scalloping_loss_db'],4))
    f = np.arange(101.)*1e7 + 9e9
    z = np.tile(np.exp(-4j*np.pi*f/C), (3,1))
    for s,flip in [('+jwt',False),('-jwt',False),('+jwt',True)]:
        d = grid(a,f,z if s=='+jwt' else z.conj(),60,extra=dict(time_convention=s))
        b = ar.prepare_azimuth_range(request(d,flip_y=flip)).items[0]
        print(s,flip,'LOS',b['range_axis'][b['display'][0].argmax()],b['display'].max())


def rounding():
    f = np.linspace(9e9,11e9,101)
    for N in (81, 91, 101):
        ideal = np.linspace(-6,6,N)
        a = np.round(ideal,1)
        for angles in (ideal,a):
            z = point(angles,f,2,0)
            b = form(grid(a,f,z),half=(2,.1))
            print(N,'latent uniform' if angles is ideal else 'as given','peak',peak(b),
                  'largest move deg',max(abs(a-b['mask_inverse']['native_azimuth_degrees'])),
                  'supported m',b['supported_half_extent'])


if __name__ == '__main__':
    ranges()
    rounding()
    seam()
