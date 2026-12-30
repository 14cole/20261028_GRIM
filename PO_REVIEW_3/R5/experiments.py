"""All comparisons use fixed inputs at the frequency scored. See README.md."""
import csv
from unittest.mock import patch
from trial import HERE, checks, m, np, trial
from ghost_backend.assembly.fields import radar_frame_basis

AZ = np.arange(0., 360., 10.)
GRAZE = np.array([0., .001, .01, .1, 1., 17., 31., 65., 89.95, 90., 106., 159., 189., 230., 274., 332.])
F = np.array([1.372, 2.851, 3.251, 4.593, 6.167, 8.431, 9.773])
# Left and right lengths, width, height in mm, fraction cut at the outside, GHz, elevation.
BLIND = {"A": (129, 194, 88, 67, .18, 7., 33.),
         "B": (274, 156, 119, 81, .31, 1.8, 47.),
         "C": (157, 116, 98, 57, -.16, 9.8, 25.)}
OFFSETS = (-60, -6, -1, 0, 1, 6, 60)  # micrometers from the longer rung
DENSE = np.linspace(1., 10., 501)
RESULTS = HERE/"evidence"


def geometry(name, offset):
    a,b,w,h,cut,frequency,el = BLIND[name]
    cutoff = 100 * m.rungs_of(np.array([m.C0/(frequency*1e9)]))[0].max()
    step = cutoff + offset/1000
    t = np.concatenate([checks.box([-a,0,0], [0,w,h]), checks.box([0,0,0], [b,w,h+step], True)])
    t[...,0] *= 1 - cut * t[...,1]/w
    return t/1000, frequency, el, cutoff, step


def carried(t, az, el, f, z=None, skin=None, bounce=1):
    shape = m.MeshShape(m.to_axis_frame(t), skin=skin)
    if shape.open_part_count or shape.part_count != len(t)//12:
        raise ValueError("changed component count")
    body = m.MeshBody(shape, bounces=bounce)
    direction, basis = radar_frame_basis(az, [el], 90.)
    edges = body.edges_at(f)
    fields = body.fields(direction, f, workers=1, edges=edges, impedance=z)
    scatter = fields[:,:,[0,2,2,1]].reshape(len(az),len(f),2,2)
    return np.einsum("nai,nfab,nbi->nfi", basis, scatter, basis), edges


def db(x):
    if not np.isfinite(x).all() or not (abs(x)>0).all():
        raise ValueError("invalid co-polar field")
    return 10*np.log10(4*np.pi*abs(x)**2)


def observe(log, name, n, az, el, f, results):
    # For each variant run both the reference (separate) and the test (grouped).
    (a,b),(c,d) = [[db(v) for v in pair] for pair in results]
    if not a.shape==b.shape==c.shape==d.shape==(len(az),len(f),2):
        raise ValueError("grid mismatch")
    original, changed = b-a, d-c
    peak0, peak1 = a.max(axis=0), c.max(axis=0)
    print(name,*(f"{np.max(abs(v)):.6g}" for v in (original,changed,c-a)),
          *(int(np.sum(abs(v)>3)) for v in (original,changed)),flush=True)
    for (i,k,j), base in np.ndenumerate(a):
        log.writerow([name,n,az[i],el,f[k],("VV","HH")[j],base,b[i,k,j],original[i,k,j],
                      peak0[k,j]-base,c[i,k,j],d[i,k,j],changed[i,k,j],peak1[k,j]-c[i,k,j]])


def joints(log, diagnostics):
    def pair(label, t, az, el, frequency, extra, cutoff, height, bounce=1):
        runs=[]
        for changed in (False, True):
            fields=[]
            with trial(contact=changed, grouping=False):
                for f in ([frequency], [extra,frequency]):
                    y, e = carried(t, az, el, f, bounce=bounce)
                    fields.append(y[:, -1:])
                    z,x,_ = e.middle.T
                    mask = ((abs(x)<1e-10) & (abs(z-t[...,2].max())<1e-10)
                            & (abs(e.along[:,2])>.9999))
                    lengths = e.length[mask] @ e.share[mask]
                    lifts = e.low.height @ e.low.share
                    w = e.rungs[:,-1]
                    diagnostics.writerow([label,frequency,cutoff,height,int(changed),f[0] if len(f)>1 else "",
                                          float(lengths @ w)*1000,float(lifts @ w)*1000])
            runs.append(fields)
        observe(log,label,len(t),az,el,[frequency],runs)

    for family in BLIND:
        for offset in OFFSETS:
            t, f, el, c, h = geometry(family, offset)
            pair(family + f"{offset:+}", t, AZ, el, f, 1.11, c, h)
    for bounce in (1,None):
        pair("R8_" + str(bounce or "auto"),checks.boxes(.008835),np.arange(0.,360.,2.),40.,
             3.4,1.,8.838834764831839,8.835,bounce)


def coated(name):
    """Two skins, varied coefficients, and all four pairs of metal states."""
    t = checks.box([0.,0.,0.],[.162,.114,.081])
    if name=="skew":
        t[...,0] += .57*t[...,2]
    elif name=="taper":
        t[...,1] *= 1.-.34*t[...,0]/.162
    skin = np.repeat([1,2,2,1,1,2],2)
    z = np.array([.41+.21j+.007*F, .79-.08j+.012j*F])
    return t, skin, z


def mixed(z):
    z = z.copy()
    z[0,[0,2,4]]=0
    z[1,[1,2,5]]=0
    return z


def coated_tests(log):
    for name, el in [("skew",0.),("taper",16.)]:
        t,skin,fixed = coated(name)
        for label,z in [("mix",mixed(fixed)), ("fixed",fixed), ("metal",0.*fixed)]:
            runs=[]
            for changed in (False,True):
                with trial(contact=False, grouping=changed):
                    grouped = carried(t,GRAZE,el,F,z,skin)[0]
                    single = np.concatenate([carried(t,GRAZE,el,[freq],z[:,j:j+1],skin)[0]
                                             for j,freq in enumerate(F)],axis=1)
                    runs.append((single,grouped))
            observe(log,name+"_"+label,len(t),GRAZE,el,F,runs)


def boundary_fields(z, limit=500):
    t = checks.box([0.,0.,0.],[.19,.14,.06]).astype("f4").astype(float)
    with patch.object(m,"_FREQUENCIES_AT_ONCE",limit):
        return checks.saved(t,GRAZE,0.,DENSE,z)


def boundary(log):
    fixed = np.full(501,100.+80j)
    mix = fixed.copy()
    mix[0]=0
    same, partition = [], []
    for changed in (False,True):
        with trial(contact=False,grouping=changed):
            reference = boundary_fields(fixed)
            grouped = boundary_fields(mix)
            together = boundary_fields(mix,501)
            same.append((reference[:,1:],grouped[:,1:]))
            partition.append((together,grouped))
    observe(log,"unchanged",12,GRAZE,0.,DENSE[1:],same)
    observe(log,"split",12,GRAZE,0.,DENSE,partition)


if __name__=="__main__":
    import gzip
    RESULTS.mkdir(exist_ok=True)
    with gzip.open(RESULTS/"levels.csv.gz","wt",newline="") as out, (RESULTS/"contact.csv").open("w",newline="") as fp:
        log = csv.writer(out,lineterminator="\n")
        log.writerow(["test","triangles","az_deg","el_deg","GHz","pol","base_dBsm","stock_dBsm",
                      "change_dB","depth_dB","trial_base_dBsm","trial_dBsm","trial_change_dB","trial_depth_dB"])
        diagnostics = csv.writer(fp,lineterminator="\n")
        diagnostics.writerow(["test","GHz","cutoff_mm","step_mm","trial","extra_GHz","seam_mm","lift_mm"])
        joints(log, diagnostics)
        coated_tests(log)
        boundary(log)
