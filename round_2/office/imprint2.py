"""Image Imprinter, simulated PowerPoint. Run with checkout root as argument.
Prediction before run: copy raw crop in original points, size and location,
leave rotation and lock alone, or fail visibly with every field restored.
A failed type read must not redirect another picture's profile.
Reference: Microsoft Learn, PowerPoint.PictureFormat.CropLeft, Remarks.
"""
import os, sys, tempfile
from types import SimpleNamespace as Obj
sys.dont_write_bytecode = True
sys.path.insert(0, sys.argv[1])
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QMessageBox
from PySide6.QtCore import QSettings
from GRIM_Backend.reports.image_imprinter import MainWindow

def collection(*items):
    return Obj(Count=len(items), Item=lambda i: items[i-1])

def group(*items):
    return Obj(Type=6, GroupItems=collection(*items))

class Pic:
    """Model unrotated frame. No change in group coordinates or link content."""
    def __init__(self, name, width=100., scale=2., kind=13, angle=0.):
        self.Name, self.Type, self.Rotation = name, kind, angle
        self.Parent = Obj(SlideIndex=3)
        self.original = width, 100.
        self.Left, self.Top = 40., 60.
        self.Width, self.Height = width*scale, 100.*scale
        self.LockAspectRatio = -1
        self.CropLeft = self.CropRight = self.CropTop = self.CropBottom = 0.
        self.PictureFormat = self
        self.fault = None

    def __getattribute__(self, key):
        if key == "Type" and self.fault == "type":
            self.fault = None
            raise RuntimeError("Type read refused")
        return object.__getattribute__(self, key)

    def __setattr__(self, key, value):
        put = object.__setattr__
        fault = getattr(self, 'fault', None)
        if key == "LockAspectRatio" and fault == ("relock" if value else "unlock"):
            put(self, "fault", None)
            raise RuntimeError("aspect write refused")
        if key == "CropBottom" and fault == "mid":
            put(self, "fault", None)
            raise RuntimeError("crop write refused")
        if key.startswith("Crop") and hasattr(self, key):
            horiz = key in ("CropLeft","CropRight")
            a, b, size, pos = (("CropLeft","CropRight","Width","Left") if horiz
                               else ("CropTop","CropBottom","Height","Top"))
            scale = getattr(self,size)/(self.original[int(not horiz)]-getattr(self,a)-getattr(self,b))
            d = (value-getattr(self,key))*scale
            if key == a:
                put(self,pos,getattr(self,pos)+d)
            put(self,size,getattr(self,size)-d)
        if key in ("Width","Height") and getattr(self,"LockAspectRatio",0):
            other = "Height" if key == "Width" else "Width"
            put(self,other,getattr(self,other)*value/getattr(self,key))
        put(self,key,value)

    def fields(self):
        return (self.Left,self.Top,self.Width,self.Height,self.LockAspectRatio,
                self.Rotation,self.CropLeft,self.CropRight,self.CropTop,self.CropBottom)

app = QApplication([])
tmp = tempfile.TemporaryDirectory()
w = MainWindow(settings=QSettings(tmp.name+"/ui.ini", QSettings.Format.IniFormat))
w.show()
QMessageBox.warning = lambda *args: None
def click(capture,*items):
    w.bridge.get_selected_shapes = lambda: collection(*items)
    (w.btn_capture if capture else w.btn_apply).click()
    app.processEvents()
    return w.status.text()

source = Pic("source")
source.CropLeft = 50.
assert source.Width == 100. and source.Left == 140.
click(True,source)
for kind, angle, scale, width in [(13,0.,.75,100.), (11,35.,3.,200.), (13,90.,4.,400.)]:
    for fail in (False, True):
        a,b = Pic("a",width,scale,kind,angle), Pic("b",width,scale,kind,angle)
        before = (a.fields(),b.fields())
        if fail:
            b.fault = "mid"
        msg = click(False,group(group(a),b))
        print("batch",kind,angle,scale,width,msg,a.fields(),b.fields())
        target = (140.,60.,100.,200.,-1,angle,50.,0.,0.,0.)
        expected = before if fail else (target,target)
        if (a.fields(),b.fields()) != expected:
            print("batch mismatch",expected)
        else:
            a.Left += .1
            assert (a.fields(), b.fields()) != expected
w.chk_crop.setChecked(False)
for fault in ("unlock","relock", None):
    a = Pic("single",150.)
    a.fault = fault
    msg = click(False,a)
    print("single",fault,msg,a.fields(), "expected",source.fields()[:6])
    if fault is None:
        assert a.fields()[:6] == source.fields()[:6]
w.chk_crop.setChecked(True)
a,b = Pic("first"),Pic("second")
a.fault,b.fault = "relock","mid"
print("two refusals",click(False,a,b),a.fields())
p,q = Pic("p"),Pic("q")
p.Left,q.Left = 10.,70.
click(True,p,q)
for fault in ("type",None):
    a,b = Pic("first"),Pic("second")
    a.fault = fault
    print("pair",fault,click(False,a,b),a.Left,b.Left,"expected 10,70 or unchanged 40,40")
    if fault is None:
        assert (a.Left,b.Left)==(10.,70.)
w.close()
tmp.cleanup()
