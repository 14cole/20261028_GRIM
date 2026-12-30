"""P38. Seven default overlays should give two different blue keys.
With a single Solid override on G, expect A to yield if automatic keys
make way for explicit ones. Check header and trace pixels independently.
Use offscreen Qt, PYTHONPATH set to the checkout. No PowerPoint.
"""
import logging
import tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from PySide6.QtCore import QSettings
from PySide6.QtWidgets import QApplication
app = QApplication([])
from GRIM_Backend.ui.app import GrimCutWindow
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.reports.report import export_report_images
logging.getLogger("matplotlib").setLevel(logging.ERROR)

def runs(indices):
    return [r for r in np.split(indices, np.flatnonzero(np.diff(indices)>1)+1) if r.size]

def blue_counts(folder):
    counts = {}
    for file in folder.rglob("*.png"):
        with Image.open(file) as im:
            blue = (np.asarray(im.convert("RGB")) == (31,95,153)).all(axis=2)
        if blue.shape[0] > 120:
            bands = runs(np.flatnonzero(blue.sum(axis=1) > 20))
            counts["plot"] = [len(runs(np.flatnonzero(blue[b].any(axis=0)))) for b in bands[::-1]]
        else:
            strips = runs(np.flatnonzero(blue.sum(axis=0) > 1))
            counts["header"] = [sum(int(s[0]) < blue.shape[1]/2 for s in strips),
                                sum(int(s[0]) >= blue.shape[1]/2 for s in strips)]
    return counts

def choose(combo,value):
    index = combo.findData(value)
    assert index >= 0
    combo.setCurrentIndex(index)

with tempfile.TemporaryDirectory() as d:
    root = Path(d)
    window = GrimCutWindow(settings=QSettings(str(root/'settings.ini'), QSettings.Format.IniFormat))
    window.show()
    p = window.ppt_workspace
    window.main_tabs.setCurrentWidget(p)
    names = list("ABCDEFG")
    p.set_dataset_catalog([(k,k,RcsGrid([0,10,20,30,40],[0],[8],['VV'],
        rcs_power=np.full((5,1,1,1),10**(i/10)))) for i,k in enumerate(names)])
    p.select_dataset_ids(names)
    for name,label,override in [('G','default',''), ('G','G solid','-'),
                                ('G','G dotted',':'), ('G','reset',''),
                                ('A','A solid','-')]:
        choose(p.series_dataset_combo,name)
        choose(p.series_line_style_combo,override)
        assert p.build_preview(),p.last_error
        plan = p.preview_plan
        entries = plan.slides[0].master_legend
        assert [e.label for e in entries] == names
        dest = root/label
        export_report_images(plan,dest)
        strokes = blue_counts(dest)
        assert set(strokes)=={'plot','header'}
        assert all(len(v)==2 and min(v)>0 for v in strokes.values())
        distinct = all((a==1)!=(g==1) for a,g in strokes.values())
        print(label,'A G',entries[0].line_style,entries[6].line_style,strokes,'distinct',distinct)
        if label == 'G dotted':
            assert distinct
