"""Exercise the unchanged six-file workflow and a disposable selection adapter."""
import csv
import json
from pathlib import Path
import resource
import sys
import time
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"R2"))
from regressions import Transfer, np
from GRIM_Backend.po.runs import RUN_COLORS
from GRIM_Backend.ui.app import GrimCutWindow
from GRIM_Backend.ui.dataset_actions import DATASET_PATH_ROLE
from PySide6.QtCore import QSettings, QTimer, Qt
from PySide6.QtWidgets import QMessageBox

STEPS = {}
LEVELS = []
NAMES = [f"box_{i}" for i in range(1,7)]


def adapter(runs,notify):
    """Report an attempted overflow to the caller and refresh the rejected row."""
    limit = len(RUN_COLORS[True])
    original = runs.set_plotted

    def checked(run, wanted=True, alone=False):
        if wanted and not alone and not run.plotted and len(runs.plotted()) >= limit:
            runs.refresh(run)
            notify(dict(accepted=False, file=Path(run.path).stem, limit=limit,
                        retained=[Path(r.path).stem for r in runs.plotted()]))
            return False
        return original(run,wanted,alone)
    return checked


class Replay(Transfer):
    def setUp(self):
        self.modal, self.sent = [], []
        self.sources = {p:p.read_bytes() for p in self.folder.glob("*.grim")}
        self.assertEqual(len(self.sources),6)
        path = self.folder/f"{self._testMethodName}.ini"
        self.w = w = GrimCutWindow(settings=QSettings(str(path),QSettings.IniFormat))
        w.show()
        self.app.processEvents()
        timer = QTimer(w)

        def dismiss():
            dialog = self.app.activeModalWidget()
            if isinstance(dialog,QMessageBox):
                self.modal.append(dialog.text())
                dialog.reject()

        timer.timeout.connect(dismiss)
        timer.start(50)
        self.addCleanup(w.hide)
        self.addCleanup(timer.stop)
        self.addCleanup(w.close)
        self.tab = w.po_solver
        w.main_tabs.setCurrentWidget(self.tab)
        self.page = page = self.tab.workspace
        page.show_in_plotting.connect(lambda data: self.sent.append([Path(p).stem for p in data["files"]]))
        for name in NAMES:
            page.open_result(str(self.folder/f"{name}.grim"))
            self.app.processEvents()
        self.runs = page.runs
        self.assertEqual([Path(r.path).stem for r in self.runs.runs],NAMES)
        self.assertEqual(w.table.rowCount(),0)

    def choose(self, names):
        self.w.main_tabs.setCurrentWidget(self.tab)
        self.app.processEvents()
        for name in NAMES:
            if name not in names:
                self.check(name,False)
        for name in names:
            self.check(name,True)
        self.assertEqual(self.marked(),names)

    def check(self,name,wanted=True):
        state = Qt.CheckState.Checked if wanted else Qt.CheckState.Unchecked
        self.runs.table.item(NAMES.index(name),0).setCheckState(state)
        self.app.processEvents()

    def marked(self):
        boxes = [name for i,name in enumerate(NAMES)
                 if self.runs.table.item(i,0).checkState()==Qt.CheckState.Checked]
        self.assertCountEqual(boxes,[Path(r.path).stem for r in self.runs.plotted()])
        return boxes

    def send(self, label, expect, loaded):
        plot = self.page.plot
        plot.along.setCurrentIndex(plot.along.findData("azimuths"))
        plot.polarization.setCurrentIndex(plot.polarization.findText("VV and HH"))
        self.assertTrue(self.page.plotting_button.isEnabled())
        self.page.plotting_button.click()
        end = time.monotonic()+30
        while True:
            self.app.processEvents()
            if not self.w._background_job_active() and not self.w._po_handover._timer.isActive():
                break
            if time.monotonic()>end:
                raise TimeoutError("waiting for Show in Plotting")
            time.sleep(.01)
        self.assertCountEqual(self.sent[-1],expect)
        self.inspect(label,expect,loaded,self.sent[-1])

    def inspect(self,label,expected,loaded,sent):
        table = self.w.table
        rows = [Path(table.item(i,1).data(DATASET_PATH_ROLE)).stem for i in range(table.rowCount())]
        selected = [rows[index.row()] for index in table.selectionModel().selectedRows()]
        self.assertCountEqual(rows,loaded)
        self.assertCountEqual(selected,expected)
        drawn = []
        for axes in self.w.plot_figure.axes:
            for line in axes.lines:
                if not np.array_equal(line.get_xdata(),self.az):
                    continue
                y = np.asarray(line.get_ydata())
                matches = [key for key,base in self.curves.items() if np.allclose(y,base,atol=1e-5,rtol=0)]
                self.assertEqual(len(matches),1,"unexpected or ambiguous line")
                pair = matches[0]
                drawn.append(pair)
                base = self.curves[pair]
                for az,value,test in zip(self.az,base,y,strict=True):
                    LEVELS.append([label,*pair,az,13,3,value,test,test-value,max(base)-value])
        self.assertCountEqual(drawn,[(name,pol) for name in expected for pol in ("VV","HH")])
        self.assertEqual(self.modal,[])
        for path,data in self.sources.items():
            self.assertEqual(path.read_bytes(),data)
        STEPS[label] = dict(po_checked=self.marked(),sent=sent,loaded=rows,plot_selected=selected,
                            curves=drawn,source_bytes_unchanged=True,modals=self.modal.copy())
        print(label,rows,selected,len(drawn),flush=True)

    def test_guard(self):
        notices=[]
        with patch.object(self.runs,"set_plotted",adapter(self.runs,notices.append)):
            self.choose(NAMES[:5])
            self.check(NAMES[5])
            self.assertEqual(self.marked(),NAMES[:5])
            self.assertEqual(notices,[dict(accepted=False,file=NAMES[5],limit=5,retained=NAMES[:5])])
            self.send("guard",NAMES[:5],NAMES[:5])
            self.choose(NAMES[1:])
            self.assertEqual(len(notices),1)
            self.send("explicit_swap",NAMES[1:],NAMES)
        STEPS["guard"]["caller_notifications"]=notices

    def two_trips(self,first):
        a,b = NAMES[:first],NAMES[first:]
        label = f"{len(a)}plus{len(b)}"
        self.choose(a)
        self.send(label+"_first",a,a)
        self.choose(b)
        self.send(label+"_second",b,NAMES)
        self.assertCountEqual(sum(self.sent,[]),NAMES)
        self.w.table.selectAll()
        self.app.processEvents()
        self.assertTrue(self.w.btn_azimuth_rect.isEnabled())
        self.w.btn_azimuth_rect.click()
        self.app.processEvents()
        self.inspect(label+"_all",NAMES,NAMES,[])

    def test_five_one(self):
        self.two_trips(5)

    def test_three_three(self):
        self.two_trips(3)


if __name__=="__main__":
    tests = unittest.TestSuite(Replay(k) for k in ("test_guard","test_five_one","test_three_three"))
    result = unittest.TextTestRunner(verbosity=2).run(tests)
    print("Peak MiB",resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    if not result.wasSuccessful():
        sys.exit(1)
    (HERE/"steps.json").write_text(json.dumps(STEPS,indent=2)+"\n")
    with (HERE/"levels.csv").open("w",newline="") as fp:
        w = csv.writer(fp,lineterminator="\n")
        w.writerow(["stage","file","pol","az_deg","el_deg","GHz","saved_dBsm","plotted_dBsm",
                    "difference_dB","below_peak_dB"])
        w.writerows(LEVELS)
