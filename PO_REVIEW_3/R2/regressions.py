"""External PO acceptance checks. No production or prior review files are edited."""
import os
import logging
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
REVIEW = HERE.parents[1]
ROOT = Path(os.environ.get("GRIM_ROOT", REVIEW)).resolve()
if not (ROOT / "GRIM_Backend/po/calculation/mesh_estimate.py").is_file():
    raise FileNotFoundError(ROOT / "GRIM_Backend/po/calculation/mesh_estimate.py")
SCRATCH = tempfile.TemporaryDirectory()
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", MKL_NUM_THREADS="1",
                  MPLBACKEND="Agg", MPLCONFIGDIR=SCRATCH.name, XDG_CACHE_HOME=SCRATCH.name,
                  QT_QPA_PLATFORM="offscreen")
sys.path[:0] = [str(ROOT), str(ROOT / "tools/GHOST")]
logging.getLogger("matplotlib.font_manager").setLevel(logging.ERROR)
import numpy as np
from scipy.spatial.transform import Rotation
from GRIM_Backend.po.calculation import mesh_estimate as m
from GRIM_Backend.geometry.surface import read_surface_blocks
from ghost_backend.assembly.fields import radar_frame_basis
from ghost_backend.execution import options

# Both Round 2 modules add the old project root to sys.path. Reuse only their
# geometry constructors, then restore the selected application's import order.
with patch.object(sys, "path", [str(REVIEW / "PO_REVIEW_2" / p) for p in ("R11","R8")] + sys.path):
    from shapes import fixture
    from joint import boxes, box

OBS = {}
LEVELS = []


class Violation(AssertionError):
    """Only a completed numerical or UI comparison can raise this."""


def require(ok, detail):
    if not ok:
        raise Violation(detail)


def case(i):
    t, tips, rotation, shift, meta = fixture(i)
    def move(x):
        result = x @ rotation.T + shift
        if meta["binary32"]:
            result = result.astype("f4").astype(float)
        return m.to_axis_frame(result)
    return move(t), move(tips), meta


class Geometry(unittest.TestCase):
    def outline(self, i):
        t, _, meta = case(i)
        body = m._round_body_of(m.MeshShape(t), "m", None)
        r = float(body.outline[:, 0].max())
        self.assertTrue(np.isfinite(r) and r > 0)
        expected = meta["radius_m"]
        OBS[f"outline_{i}"] = dict(faces=len(t), expected_mm=expected*1000, actual_mm=r*1000)
        return 100*(r/expected-1)

    def test_outline_control(self):
        self.assertLessEqual(abs(self.outline(0)), 1.)

    def test_outline(self):
        errors = {i:self.outline(i) for i in (52,372)}
        require(max(abs(e) for e in errors.values()) <= 1., f"radius error in percent {errors}")

    def corners(self, i):
        t, tips, meta = case(i)
        shape = m.MeshShape(t)
        self.assertEqual(shape.open_part_count, 0)
        self.assertGreater(len(tips), 0)
        absent = []
        for j, tip in enumerate(tips):
            # The source mesh, before the solver's normal replacement, is the oracle.
            incident = np.any(np.linalg.norm(t[:,:,None]-tip,axis=3)<1e-11,axis=1).all(axis=1)
            self.assertEqual(incident.sum(), 2)
            face = t[incident]
            n = np.cross(face[:,1]-face[:,0], face[:,2]-face[:,0])
            n /= np.linalg.norm(n, axis=1)[:,None]
            self.assertLess(abs(n[0]@n[1]), 2e-3)
            if not any(np.any(np.max(abs(shape.edges-pair),axis=(1,2)) <
                              1e-6*meta["length_m"]) for pair in (tip,tip[::-1])):
                absent.append(j)
        OBS[f"corners_{i}"] = dict(faces=len(t), expected=len(tips), absent=absent)
        return absent

    def test_edge_control(self):
        self.assertEqual(self.corners(0), [])

    def test_edge(self):
        missing = {i:self.corners(i) for i in (39,787,851)}
        require(not any(missing.values()), f"missing right-angle tip edges {missing}")


def compare(name, n, az, el, f, base, other):
    a, b = (np.asarray(v) for v in (base, other))
    for v in (a,b):
        if v.shape != (len(az),len(f),2) or not np.isfinite(v).all() or not np.all(abs(v)>0):
            raise ValueError(f"{name} invalid co-polar field {v.shape}")
    a, b = (10*np.log10(4*np.pi*abs(v)**2) for v in (a,b))
    peak = a.max(axis=0)
    for (i,k,j), val in np.ndenumerate(a):
        LEVELS.append([name,n,az[i],el,f[k],("VV","HH")[j],val,b[i,k,j],b[i,k,j]-val,peak[k,j]-val])
    worst = float(np.max(abs(b-a)))
    OBS[name] = dict(max_abs_dB=worst, samples=a.size, over3=int((abs(b-a)>3).sum()))
    return worst


def write_stl(stl,t):
    stl.write_text("solid shape\n" + "".join("facet normal 0 0 0\nouter loop\n" +
        "".join("vertex %.17g %.17g %.17g\n"%tuple(v) for v in face) +
        "endloop\nendfacet\n" for face in t) + "endsolid shape\n")


def saved(t, az, el, f, coating=None):
    """One bounce, a real file-level solve, then read both co-polar channels."""
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        stl = p/"fixture.stl"
        write_stl(stl,t)
        coat = None
        if coating is not None:
            coat = p/"coat.csv"
            coat.write_text("frequency_hz,resistance_ohm,reactance_ohm\n" +
                            "".join(f"{freq*1e9:.15g},{z.real},{z.imag}\n"
                                    for freq,z in zip(f,coating,strict=True)))
        with patch.object(options, "fresh_cpu_budget", return_value=1):
            info = m.estimate_body_from_mesh(stl,units="m",coating=coat,output_grim=p/"test.grim",
                    frequencies_ghz=f, azimuths_deg=az, elevations_deg=[el], bounces=1)
        with np.load(info["output"]) as z:
            for key, values in [("frequencies",f),("azimuths",az),("elevations",[el])]:
                np.testing.assert_allclose(z[key], values, atol=1e-10, rtol=0)
            return z["rcs_complex"][:,0,:,:2]


class Frequency(unittest.TestCase):
    def joint(self,h):
        t = boxes(h/1000)
        az = np.array([0.,16.,30.,60.,90.,120.,144.,166.,180.,210.,270.,330.])
        self.assertEqual(m.MeshShape(m.to_axis_frame(t)).part_count,2)
        a = saved(t,az,40.,[3.4])
        b = saved(t,az,40.,[1.,3.4])[:,1:]
        return compare(f"joint_{h:.3f}",len(t),az,40.,[3.4],a,b)

    def test_joint_control(self):
        for h in (8.830,8.840):
            self.assertLessEqual(self.joint(h),1e-6)

    def test_joint(self):
        error = self.joint(8.835)
        require(error <= 1e-6, f"3.4 GHz changed by up to {error:.6g} dB when 1 GHz was added")


class Metal(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        t = box([0.,0.,0.],[.19,.14,.06]).astype("f4").astype(float)
        cls.az = np.array([0.,.01,1.,20.,40.,60.,89.99,90.])
        cls.f = np.array([1.,1.018,10.])
        z = 100+80j
        cls.fixed,cls.mixed,cls.zero,cls.bare = [
            saved(t,cls.az,0.,cls.f,coat) for coat in ([z,z,z],[0,z,z],[0]*3,None)]

    def test_metal_control(self):
        self.assertLessEqual(compare("zero_bare",12,self.az,0.,self.f,self.bare,self.zero),1e-6)
        self.assertLessEqual(compare("mixed_first",12,self.az,0.,self.f[:1],
                                     self.bare[:,:1],self.mixed[:,:1]),1e-6)
        self.assertGreater(float(abs(self.fixed-self.bare).max()),1e-5)

    def test_mixed(self):
        delta = compare("mixed",12,self.az,0.,self.f[1:],self.fixed[:,1:],self.mixed[:,1:])
        require(delta <= 1e-6, f"unchanged coated samples shifted up to {delta:.8g} dB")


def radar(t,az,el):
    direction, basis = radar_frame_basis(az,[el],90.)
    body = m.MeshBody(m.MeshShape(m.to_axis_frame(t)))
    field = body.fields(direction,[10.],workers=1)
    scatter = field[:,:,[0,2,2,1]].reshape(len(az),1,2,2)
    return np.einsum("nai,nfab,nbi->nfi",basis,scatter,basis)


def flip_diagonals(t):
    """Choose disjoint strictly convex coplanar pairs in F6 order."""
    def adjacency(x):
        _, idx = np.unique(x.reshape(-1,3),axis=0,return_inverse=True)
        idx = idx.reshape(-1,3)
        sides = np.stack([np.roll(idx,-1,axis=1), np.roll(idx,1,axis=1)],axis=2)
        _, pairs, counts = np.unique(np.sort(sides.reshape(-1,2)),axis=0,
                                     return_inverse=True,return_counts=True)
        np.testing.assert_array_equal(counts, 2)
        order = np.argsort(pairs.ravel()).reshape(-1,2)
        opposite = np.empty(idx.size, int)
        opposite[order] = order[:,::-1]
        return opposite.reshape(idx.shape)

    opp = adjacency(t)
    a,b,c,d = t, np.roll(t,-1,axis=1),np.roll(t,1,axis=1),t.reshape(-1,3)[opp]
    norm = np.cross(b-a,c-a)
    norm /= np.linalg.norm(norm,axis=2,keepdims=True)
    scale = np.linalg.norm(np.ptp(t.reshape(-1,3),axis=0))
    dot = lambda x: (norm*x).sum(axis=2)
    keep = ((abs(dot(d-a)) < scale*1e-13) &
            (dot(np.cross(b-a,d-a)) > scale**2*1e-9) &
            (dot(np.cross(d-a,c-a)) > scale**2*1e-9))
    out, used = t.copy(), set()
    for j,k in zip(*np.nonzero(keep)):
        other = int(opp[j,k]//3)
        if j in used or other in used:
            continue
        out[j],out[other] = [a[j,k],b[j,k],d[j,k]], [a[j,k],d[j,k],c[j,k]]
        used.update((j,other))
    adjacency(out)
    def invariants(x):
        n = np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0])
        return np.linalg.norm(n,axis=1).sum()/2,(n*x[:,0]).sum()/6
    np.testing.assert_allclose(invariants(out),invariants(t),rtol=1e-12,atol=0)
    return out,len(used)//2


class Transform(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.t = fixture(39)[0]
        cls.az = np.array([11.,37.,79.5,103.,161.,213.])
        cls.ref = radar(cls.t,cls.az,13.)

    def test_turn_control(self):
        # 360 degrees gives the same radar directions and the same unmodified mesh.
        self.assertLessEqual(compare("full_turn",len(self.t),self.az,13.,[10.],self.ref,
                                     radar(self.t,self.az+360,13.)), 1e-6)

    def test_turn(self):
        R = Rotation.from_euler("z",33,degrees=True).as_matrix()
        delta = compare("turn",len(self.t),self.az,13.,[10.],self.ref,radar(self.t@R.T,self.az+33,13.))
        require(delta <= 3., f"rigid turn changed the level by up to {delta:.6g} dB")

    def test_mirror(self):
        az = (180-self.az)%360
        order = np.argsort(az)
        flipped = radar(self.t*[-1,1,1], az[order],13.)[np.argsort(order)]
        error = compare("mirror",len(self.t),self.az,13.,[10.],self.ref,flipped)
        require(error <= 3., f"reflection changed the level by up to {error:.6g} dB")

    def test_diagonal_control(self):
        t = box([0.,0.,0.],[.19,.14,.06])
        alt, n = flip_diagonals(t)
        self.assertEqual(n,6)
        a,b = (radar(x,self.az,13.) for x in (t,alt))
        self.assertLessEqual(compare("box_diagonals",12,self.az,13.,[10.],a,b),1e-6)

    def test_diagonals(self):
        mesh = REVIEW/"GRIM_Backend/po/example/rocket.exo"
        t = read_surface_blocks(str(mesh))[0]*.0254
        alt,n = flip_diagonals(t)
        self.assertEqual((len(t),n),(3664,1082))
        az = np.array([0.,30.,45.,60.,89.,90.,144.,222.,265.,270.,310.])
        a,b = (radar(x,az,60.) for x in (t,alt))
        error = compare("diagonal",len(t),az,60.,[10.],a,b)
        require(error <= 3., f"coplanar diagonal flips changed the level by up to {error:.6g} dB")


class Transfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        cls.app = QApplication.instance() or QApplication([])
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.folder = Path(tmp.name)
        cls.az = np.arange(0.,360.,30.)
        cls.curves = {}
        for i in range(6):
            stem = f"box_{i+1}"
            t = box([0.,0.,0.],[.19,.14,.06+.011*i])
            path = cls.folder / f"{stem}.stl"
            write_stl(path,t)
            with patch.object(options,"fresh_cpu_budget",return_value=1):
                out = m.estimate_body_from_mesh(path,units="m",output_grim=path.with_suffix(".grim"),
                        frequencies_ghz=[3.],azimuths_deg=cls.az,elevations_deg=[13.],bounces=1)
            with np.load(out["output"]) as z:
                for j,pol in enumerate(("VV","HH")):
                    cls.curves[stem,pol] = 10*np.log10(4*np.pi*abs(z["rcs_complex"][:,0,0,j])**2)
        # Every identity can be determined from the data, independently of labeling.
        y = np.array(list(cls.curves.values()))
        separation = np.max(abs(y[:,None]-y),axis=-1)
        if not np.all(separation[np.triu_indices(len(y),1)] > 1e-3):
            raise ValueError("ambiguous curve fingerprints")

    def transfer(self, count):
        import time
        from PySide6.QtCore import QSettings, QTimer, Qt
        from PySide6.QtWidgets import QMessageBox
        from GRIM_Backend.ui.app import GrimCutWindow
        window = GrimCutWindow(settings=QSettings(str(self.folder/f"settings{count}.ini"),QSettings.IniFormat))
        self.addCleanup(window.hide)
        window.show()
        self.app.processEvents()
        tab = window.po_solver
        window.main_tabs.setCurrentWidget(tab)
        page, notices = tab.workspace, []

        def dismiss():
            modal = self.app.activeModalWidget()
            if isinstance(modal,QMessageBox):
                notices.append(modal.text())
                modal.reject()

        timer = QTimer(window)
        timer.timeout.connect(dismiss)
        timer.start(50)
        self.addCleanup(timer.stop)
        self.addCleanup(window.close)
        requested = [f"box_{i+1}" for i in range(count)]
        for name in requested:
            page.open_result(str(self.folder/f"{name}.grim"))
            self.app.processEvents()
        runs = page.runs
        self.assertEqual([Path(r.path).stem for r in runs.runs],requested)
        runs.set_plotted(runs.runs[0],alone=True)
        selected = lambda: [Path(r.path).stem for r in runs.plotted()]
        for i in range(1,count):
            if i <= 5:
                self.assertEqual(selected(),requested[:i])
            runs.table.item(i,0).setCheckState(Qt.CheckState.Checked)
            self.app.processEvents()
        selected_files = selected()
        plot = page.plot
        plot.along.setCurrentIndex(plot.along.findData("azimuths"))
        plot.polarization.setCurrentIndex(plot.polarization.findText("VV and HH"))
        self.assertTrue(page.plotting_button.isEnabled())
        page.plotting_button.click()
        deadline = time.monotonic()+30.
        while True:
            self.app.processEvents()
            if not window._background_job_active() and not window._po_handover._timer.isActive():
                break
            if time.monotonic() > deadline:
                raise TimeoutError("Plotting transfer timed out")
            time.sleep(.01)
        drawn = []
        for axes in window.plot_figure.axes:
            for line in axes.lines:
                if not np.array_equal(line.get_xdata(),self.az):
                    continue
                matches = [key for key,y in self.curves.items()
                           if np.allclose(y,line.get_ydata(),atol=1e-5,rtol=0)]
                self.assertEqual(len(matches),1,"unexpected or ambiguous Plotting curve")
                drawn.append(matches[0])
        self.assertEqual(window.table.rowCount(),len(selected_files))
        self.assertCountEqual(drawn, [(name,pol) for name in selected_files for pol in ("VV","HH")])
        self.assertTrue(all((self.folder/f"{name}.grim").exists() for name in requested))
        OBS[f"transfer_{count}"] = dict(requested=requested, selected=selected_files,
                                        plotted=drawn, modal_messages=list(notices))
        return requested, selected_files

    def test_transfer_control(self):
        requested, actual = self.transfer(5)
        self.assertCountEqual(actual,requested)

    def test_transfer(self):
        requested, actual = self.transfer(6)
        # A limit is acceptable if an attempt to add a sixth file preserves the first five.
        require(set(requested[:5]).issubset(actual), f"prior selection displaced, retained {actual}")
