"""Transformations and local continuity checks for selected generated meshes."""
from shapes import HERE, fixture, m, np, csv, time, Rotation
from ghost_backend.assembly.fields import radar_frame_basis

AZ = np.array([11., 11.0001, 37., 79.5, 103., 161., 213.])
EL = 13.
F = np.array([2., 5., 5.0001, 10.])
Z = .48+.26j
CASES = (0, 13, 18, 23, 32, 39, 49, 55, 64, 78)


def body(t):
    return m.MeshBody(m.MeshShape(m.to_axis_frame(t)))


def fields(b, az=AZ, f=F, z=None):
    # The solver requires increasing azimuth. Restore the original order for the mirror.
    az = az % 360
    order = np.argsort(az)
    d, basis = radar_frame_basis(az[order], [EL], 90)
    v = b.fields(d, f, impedance=None if z is None else np.full(len(f),z), workers=1)
    ff = v[:, :, [0,2,2,1]].reshape(len(az),len(f),2,2)
    radar = np.einsum("nai,nfab,nbi->nfi",basis,ff,basis)
    return radar[np.argsort(order)]


def db(z):
    assert np.all(np.isfinite(z)) and np.all(abs(z)>0)
    return 10*np.log10(4*np.pi*abs(z)**2)


def run(i, out):
    t, _, _, _, info = fixture(i)
    b = body(t)
    base = fields(b)

    def compare(name, x, ref=base, az=AZ, f=F):
        d, r = db(x), db(ref)
        peak = db(base).max(axis=(0,2)) if name != "duality" else r.max(axis=(0,2))
        peak = peak[[1]] if name == "frequency" else peak
        for (j,k,p), val in np.ndenumerate(d):
            out.writerow([i, info["triangles"], name, az[j], EL, f[k], ("VV","HH")[p], r[j,k,p],
                          val, val-r[j,k,p], peak[k]-r[j,k,p], abs(x[j,k,p]-ref[j,k,p])])
    compare("angle", base[1:2], base[:1], AZ[:1])
    compare("frequency", base[:,2:3], base[:,1:2], AZ, F[1:2])
    compare("mirror", fields(body(t*[-1,1,1]),180-AZ))
    R = Rotation.from_euler("z", 33, degrees=True).as_matrix()
    compare("turn", fields(body(t@R.T),AZ+33))
    compare("scale", fields(body(t*2),AZ,F/2)/2)
    compare("duality", fields(b,z=1/Z)[:,:,::-1], fields(b,z=Z))


if __name__ == "__main__":
    start = time.perf_counter()
    with (HERE/"laws.csv").open("w",newline="") as fp:
        out = csv.writer(fp,lineterminator="\n")
        out.writerow(["case","triangles","test","base_az_deg","base_el_deg","base_GHz","base_pol","base_dBsm",
                      "test_normalized_dBsm","difference_dB","base_depth_dB","complex_distance_m"])
        for i in CASES:
            run(i,out)
            fp.flush()
            print(i,time.perf_counter()-start,flush=True)
