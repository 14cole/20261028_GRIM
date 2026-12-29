"""GHOST 2-D monostatic engine through GRIM headless Assembly and backprojection."""
import numpy as np
from ghost_backend.twod.solver import solve_monostatic_rcs_2d
from ghost_backend.io.grim import export_result_to_grim
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.assembly.headless import Vehicle
from GRIM_Backend.isar.masking import comparison_cuts, image_from_band
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from reference import AZ, F
from efie import C, INCH

POL = ['HH', 'VV']
SCALE = np.sqrt(4*np.pi)


def section(out, gap, width=6, density=16, freq=F):
    stem = f"section_{width}_{density}_{gap}"
    a = width/2
    strips = [(-a, -gap/2), (gap/2, a)] if gap else [(-a, a)]
    seg = [dict(name=f"Sheet{i}", properties=[1, round((x2-x1)*density), 1, 0, 0],
                point_pairs=[dict(x1=x1, y1=0, x2=x2, y2=0)])
           for i, (x1, x2) in enumerate(strips)]
    geo = dict(segments=seg, ibcs=[[1, 'constant', 50, 0, 50, 0]])
    result = solve_monostatic_rcs_2d(geo, list(freq), [85., 90., 95.])
    path = out/(stem+".grim")
    export_result_to_grim(result, str(path))
    field = [[complex(s["rcs_amp_real"], s["rcs_amp_imag"]) for s in result["samples"]
              if s["polarization"] == p and s["theta_inc_deg"] == 90.] for p in POL]
    return np.array(field), path


def grid(field):
    data = np.stack([*field, np.zeros_like(field[0])], axis=-1)
    return RcsGrid(AZ, [0.], F, [*POL, "VH"], rcs=SCALE*data[:, None],
                   units=dict(azimuth="deg", elevation="deg", frequency="GHz",
                              rcs_linear_quantity="sigma_3d", rcs_log_unit="dBsm"),
                   extra=dict(time_convention="exp(+jwt)"))


def read(path):
    obj = RcsGrid.load(str(path))
    assert np.allclose(obj.azimuths, AZ)
    return np.stack([obj.rcs[:, 0, :, list(obj.polarizations).index(p)] for p in POL])/SCALE


def placement(out, base, solid, slotted, shift=0.):
    csv = out/"line.csv"
    csv.write_text(f"line,x,y,z,nx,ny,nz\nopening,{shift},-12,0,1,0,0\nopening,{shift},12,0,1,0,0\n")
    mesh = out/"panel.stl"
    points = [(-12,-3), (12,-3), (12,3), (-12,3)]
    with mesh.open("w") as stl:
        print("solid panel", file=stl)
        for face in [(0,1,2), (2,3,0)]:
            print("facet normal 1 0 0\nouter loop", file=stl)
            for j in face:
                y, z = points[j]
                print(f"vertex {shift} {y} {z}", file=stl)
            print("endloop\nendfacet", file=stl)
        print("endsolid panel", file=stl)
    vehicle = Vehicle(base, mesh, units="inches")
    vehicle.add_line(slotted, csv, name="opening", without_gap=solid)
    path = out/f"panel{shift}.grim"
    vehicle.build(path)
    return read(path) - read(base)


def analytic(b, shift=0., freq=F, length=24):
    k = 2*np.pi*freq*1e9/C
    a = np.radians(AZ)[:, None]
    L = length*INCH
    wave = np.exp(2j*k*shift*INCH*np.cos(a))*np.sinc(k*L*np.sin(a)/np.pi)
    return L/(4*np.pi)*np.array([-b[0], b[1]])[:, None]*wave


def image_check(image, plane):
    # Direct polar sum with separable Hann windows. Compare all pixels down to
    # -30 dB of the peak, avoiding a giant pixel-by-sample outer product.
    w = np.hanning(len(AZ))[:, None]*np.hanning(len(F))
    phi = np.radians(AZ)[:, None]
    k2 = 4*np.pi*F*1e9/C
    along = np.exp(1j*np.outer(image.x, np.sin(phi)*k2))
    down = np.exp(1j*np.outer(np.cos(phi)*k2, image.y))
    truth = abs((along * (SCALE*w*plane/w.sum()).ravel()) @ down)
    ok = truth >= truth.max()*10**(-30/20)
    return np.max(abs(20*np.log10(image.magnitude[ok]/truth[ok])))


def cut(field, margin=4., verify_image=False):
    levels, pixels, residuals = [], [], []
    for p, plane in zip(POL, field):
        data = RcsGrid(AZ, [0.], F*1e9, [p], rcs=SCALE*plane[:, None, :, None],
                       units=dict(azimuth="deg", elevation="deg", frequency="Hz"))
        band = form_isar(data, reconstruction="backprojection", aperture_mode="coherent",
                         retain_complex=True)[0][0]
        image = image_from_band(band, dict(dataset=data, pol_idx=0))
        x, y = (12+margin)*INCH, margin*INCH
        box = np.array([[-x, -y], [x, -y], [x, y], [-x, y]])
        (inc, inside), (_, outside) = comparison_cuts(image, box, name="panel")
        levels.append(inside.rcs[:, 0, :, 0]/SCALE)
        pixels.append(image_check(image, plane) if verify_image else None)
        residuals.append(inc.inverse["native_fit"]["relative_complex_residual"])
        assert np.max(abs(inside.rcs+outside.rcs-data.rcs)) < 1e-7
    return np.stack(levels), pixels, residuals
