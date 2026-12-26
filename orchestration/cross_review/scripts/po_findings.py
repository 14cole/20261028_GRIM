"""The findings of the reviewer of the PO Solver tab, repeated in the tab itself: po_findings.py NUMBER..."""
import os, sys, time, threading, shutil, json, warnings
from pathlib import Path
from unittest import mock
sys.path.insert(0, os.path.join(os.environ['TREE'], 'tools', 'GHOST'))
import numpy as np
import tests.test_po_solver as t
from tests.test_po_solver import *          # noqa
from tests.test_assembly_features import write_stl, box
C = 299792458.0


def cuboid(x, y, z, corner=False):
    """A closed box of these sides in meters, centered or with a corner at the origin."""
    b = box()                                   # 0.4 x 1 x 0.2, centered?
    b = np.asarray(b, float)
    low, high = b.reshape(-1, 3).min(0), b.reshape(-1, 3).max(0)
    unit = (b - low) / (high - low)
    return (unit - (0 if corner else .5)) * [x, y, z]


class F(t.PoSolver):
    def runTest(self): pass

    def f(self, number):
        print(f'--- finding {number}', flush=True)
        getattr(self, f'f{number}')()

    def shown(self):
        found, missing = self.page.plot.curves()
        return [(run.name, name, np.round(s, 6).tolist()[:4], np.round(l, 4).tolist()[:4]) for run, name, s, l in found], missing

    # 2: the plot takes the first close sample
    def f2(self):
        L = 8.588425646932599
        a, b, c, d = np.array([[0,0,0],[L,0,0],[L,0,1],[0,0,1]], float)
        tri = np.array([[a,b,c],[a,c,d]])
        print('normal', np.cross(tri[0,1]-tri[0,0], tri[0,2]-tri[0,0])/L)
        write_stl(self.dir/'plate.stl', tri)
        self.enter('plate.stl', '10', '270.10001 270.10025', '0 1')
        self.page.bounces.setValue(1) if hasattr(self.page, 'bounces') and hasattr(self.page.bounces,'setValue') else None
        self.solve()
        run = self.page.runs.current(); g = RcsGrid.load(run.path)
        print('file azimuths', g.azimuths, 'VV el 0', 10*np.log10(g.rcs_power[:,0,0,0]))
        lam = C/10e9
        for az in (270.10001, 270.10025):
            dd = np.radians(az-270); print('  formula', az, 20*np.log10(abs(L*np.cos(dd)/lam*np.sinc(2*L*np.sin(dd)/lam)*np.sqrt(4*np.pi))))
        p = self.page.plot
        p.along.setCurrentIndex(p.along.findData('elevations')); p._along_changed()
        ch = p.at['azimuths'][1]; print('choices', [ch.itemText(i) for i in range(ch.count())])
        for i in range(ch.count()):
            ch.setCurrentIndex(i); print('  chosen', ch.currentData(), self.shown()[0][0][3])

    def two(self):
        """A at 3 GHz and B at 4 GHz, both opened and checked."""
        write_stl(self.dir/'a.stl', cuboid(.4,1,.2)); write_stl(self.dir/'b.stl', cuboid(.4,1.5,.2))
        for n,f in (('a',3e0),('b',4e0)):
            mesh_estimate.estimate_body_from_mesh(mesh=str(self.dir/f'{n}.stl'), units='meters', frequencies_ghz=(f,),
                azimuths_deg=tuple(range(0,360,30)), elevations_deg=(0.,), output_grim=str(self.dir/f'{n}.grim'), bounces=1)

    # 4: a result that is replaced from outside
    def f4(self):
        self.two(); page = self.page
        page.open_result(str(self.dir/'a.grim')); print('shown', self.shown()[0][0])
        write_stl(self.dir/'c.stl', cuboid(.4,2,.2))
        os.remove(self.dir/'a.grim')
        mesh_estimate.estimate_body_from_mesh(mesh=str(self.dir/'c.stl'), units='meters', frequencies_ghz=(3.,),
                azimuths_deg=tuple(range(0,360,30)), elevations_deg=(0.,), output_grim=str(self.dir/'a.grim'), bounces=1)
        sent=[]; page.show_in_plotting.connect(sent.append); page.use_in_assembly.connect(sent.append)
        page.plotting_button.click(); page.assembly_button.click()
        g = RcsGrid.load(sent[0]['files'][0]); print('PO still shows', self.shown()[0][0][3][0], ' the file that is handed over holds', 10*np.log10(g.rcs_power[0,0,0,0]))
        print('handed to Assembly:', sent[1], 'error:', page.error.text() if page.error.isVisible() else None)

    # 5: a coating that changes while the mesh is read
    def f5(self):
        page = self.page; ram = self.dir/'ram.csv'; ram.write_text(t.RAM)
        self.enter('box.stl', '3', '0:360:30', '0'); self.coat(ram)
        write_stl(self.dir/'box.stl', 1.0*box()); os.utime(self.dir/'box.stl', ns=(1,1))
        go, read = threading.Event(), po.MeshSurvey._read
        def slowly(s, mesh): go.wait(10); read(s, mesh)
        with mock.patch.object(po.MeshSurvey, '_read', slowly):
            page.solve_button.click(); print('reading:', page.solve_button.text())
            time.sleep(.05); ram.write_text(t.RAM.replace('100,140','300,40').replace('140,160','320,60'))
            go.set(); self.until(lambda: not page.job_is_running())
        run = page.runs.current(); print('state', run.state, run.said, '| error:', page.error.text() if page.error.isVisible() else None)
        from hashlib import sha256
        if run.record: print('coating digest is the new one:', (run.record.get('coating_sha256') or '') == sha256(ram.read_bytes()).hexdigest(), list(run.record)[:40])

    # 6: the look of the bounces
    def f6(self):
        page = self.page; self.enter('box.stl','3','350 370 450','0 75.04'); self.solve()
        page.bounce_row.wanted.setChecked(True); self.look()
        for look in ((450.,0.),(370.,0.),(350.,75.04)):
            page.plot.picked.emit(look); self.look()
            az, el = np.radians(look); want = [np.cos(el)*np.cos(az), np.cos(el)*np.sin(az), np.sin(el)]
            got = page._ray_survey.paths.toward if page._ray_survey is not None else None
            print('  clicked', look, 'row says', page.bounce_row.look(), 'toward', np.round(got,5), 'wanted', np.round(want,5))

    # 8: a file that appears while the run goes on
    def f8(self):
        page = self.page; self.enter('box.stl','3','0:360:30','0')
        other = self.dir/'five.grim'
        mesh_estimate.estimate_body_from_mesh(mesh=str(self.dir/'box.stl'), units='meters', frequencies_ghz=(5.,),
                azimuths_deg=(0.,90.), elevations_deg=(0.,), output_grim=str(other), bounces=1)
        out = Path(page.output.path()); go = threading.Event(); real = mesh_estimate.estimate_body_from_mesh
        def held(**k): go.wait(10); return real(**k)
        module = load_module()
        with mock.patch.object(module, 'estimate_body_from_mesh', held), mock.patch.object(QMessageBox,'question') as q:
            page.solve_button.click(); self.until(lambda: page.runs.current() is not None and page.runs.current().state=='Running')
            shutil.copy(other, out); go.set(); self.until(lambda: not page.job_is_running())
            print('asked', q.call_count)
        print('wrote', page.runs.current().path, 'file has', RcsGrid.load(str(out)).frequencies, page.error.text() if page.error.isVisible() else None)

    # 9: consent after Cancel
    def f9(self):
        page = self.page; self.enter('box.stl','3','0:360:30','0'); self.solve(); target = Path(page.result)
        page.runs.remove_button.click(); page.output.set_path(str(target))
        write_stl(self.dir/'box.stl', 1.0*box()); os.utime(self.dir/'box.stl', ns=(1,1))
        go, read = threading.Event(), po.MeshSurvey._read
        def slowly(s, mesh): go.wait(10); read(s, mesh)
        with mock.patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes) as q:
            with mock.patch.object(po.MeshSurvey, '_read', slowly):
                page.solve_button.click(); print('first: asked', q.call_count, page.solve_button.text()); page.solve_button.click(); print('canceled:', page.solve_button.text())
                go.set(); self.look()
            other = self.dir/'five.grim'
            mesh_estimate.estimate_body_from_mesh(mesh=str(self.dir/'box.stl'), units='meters', frequencies_ghz=(5.,),
                azimuths_deg=(0.,90.), elevations_deg=(0.,), output_grim=str(other), bounces=1)
            shutil.copy(other, target); enter_samples(page.axes['frequencies_ghz'], '4'); self.look(); n = q.call_count
            page.solve_button.click(); self.until(lambda: not page.job_is_running())
            print('asked again', q.call_count-n, 'the file has now', RcsGrid.load(str(target)).frequencies)

    # 10: a long list
    def f10(self):
        page = self.page; text = ' '.join(str(i/100) for i in range(5400) if i%3 or i%5); print('letters', len(text), 'looks', len(text.split()))
        self.enter('box.stl','3',text,'0'); print('entered', len(page.axes['azimuths_deg'].samples())); 
        page.bounces.setValue(1) if hasattr(getattr(page,'bounces',None),'setValue') else None
        self.solve(); path = page.result; print('in the file', len(RcsGrid.load(path).azimuths))
        enter_samples(page.axes['azimuths_deg'],'7'); self.reuse(path)
        s = page.axes['azimuths_deg'].samples(); print('after Use these settings', len(s), 'last', s[-1], '| error:', page.error.text() if page.error.isVisible() else None)

    # 11: a fine step
    def f11(self):
        page = self.page; self.enter('box.stl','3','40:40.003:0.001','0'); print('entered', page.axes['azimuths_deg'].samples()); self.solve(); path = page.result
        enter_samples(page.axes['azimuths_deg'],'7')
        try: self.reuse(path)
        except Exception as e: print('  raised', type(e).__name__, e)
        print('after Use these settings', page.axes['azimuths_deg'].entered(), page.axes['azimuths_deg'].samples(), '| error:', page.error.text() if page.error.isVisible() else None)

    # 12: list and range
    def f12(self):
        page = self.page
        for text in ('0 90 180 270 360','0:360:90'):
            self.enter('box.stl','3',text,'0'); self.solve(); print('  ',text,'->',RcsGrid.load(page.result).azimuths)

    # 13: a mesh without area
    def f13(self):
        write_stl(self.dir/'line.stl', np.array([[[0,0,0],[1,0,0],[.5,0,0]]], float)); page = self.page
        with warnings.catch_warnings(record=True) as w:
            warnings.simplefilter('always'); self.enter('line.stl','3','0 90','0'); print('hint', page.mesh_hint.text(), '| size', page.mesh_size.text())
            page.solve_button.click(); self.until(lambda: not page.job_is_running())
        run = page.runs.current(); print('state', run.state if run else None, '| error', page.error.text() if page.error.isVisible() else None, '| warnings', {str(x.message)[:60] for x in w})
        if run and run.state=='Done': print('levels', run.levels['VV'].ravel(), 'checks', run.checks())

    # 14: a run with one look
    def f14(self):
        write_stl(self.dir/'s.stl', cuboid(.4,1,.2,True)); write_stl(self.dir/'o.stl', cuboid(.8,1,.2,True))
        for n,az in (('s',tuple(range(0,181,10))),('o',(63.,))):
            mesh_estimate.estimate_body_from_mesh(mesh=str(self.dir/f'{n}.stl'), units='meters', frequencies_ghz=(3.,), azimuths_deg=az, elevations_deg=(0.,), output_grim=str(self.dir/f'{n}.grim'), bounces=1)
        page = self.page; page.open_result(str(self.dir/'s.grim')); page.open_result(str(self.dir/'o.grim')); page.resize(1400,900); self.look()
        p = page.plot; ax = p.figure.axes[0]; print([ (l.get_label(), l.get_marker(), l.get_linestyle(), np.round(l.get_ydata(),4).tolist()[:3]) for l in ax.lines])
        p.canvas.draw(); one = np.asarray(p.canvas.buffer_rgba()).copy(); line = [l for l in ax.lines if len(l.get_xdata())==1 and l.get_label().strip()][0]
        line.set_visible(False); p.canvas.draw(); two = np.asarray(p.canvas.buffer_rgba()).copy(); print('pixels that show the run with one look:', int(np.any(one!=two,axis=2).sum()))
        line.set_visible(True); line.set_marker('o'); p.canvas.draw(); print('with a marker:', int(np.any(np.asarray(p.canvas.buffer_rgba())!=two,axis=2).sum()))


def load_module():
    from GRIM_Backend.integrations.ghost import load_ghost_module
    return load_ghost_module('ghost_backend.assembly.mesh_estimate')


for n in sys.argv[1:]:
    case = F(); start = time.time()
    try:
        case.setUp(); case.f(n)
    except BaseException as e:
        import traceback; traceback.print_exc()
    finally:
        try: case.doCleanups()
        except Exception as e: print('cleanup', e)
    print(f'    ({time.time()-start:.0f} s)', flush=True)
os._exit(0)
