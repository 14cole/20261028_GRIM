"""P25/P26 retest. Simulated PowerPoint, python follow.py CHECKOUT.
Predict refusal without changing any picture, or complete pairwise edits.
Preserve the destination's aspect lock, name any incomplete rollback.
"""
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,sys.argv[1])
from types import SimpleNamespace as Obj
from GRIM_Backend.reports.image_imprinter import PowerPointBridge,ApplyOptions

def selected(*args):
    return Obj(Count=len(args),Item=lambda i:args[i-1])

class Picture:
    Parent=Obj(SlideIndex=3)
    Top=40.
    LockAspectRatio=-1
    Height=200.
    def __init__(self,name,x,width=300.,kind=13):
        self.Name,self.Left,self.Width,self.Type=name,x,width,kind
        self.PictureFormat=Obj(CropLeft=0.,CropRight=0.,CropTop=0.,CropBottom=0.)
        self.PlaceholderFormat=Obj(ContainedType=13)
        self.faults=[]
    def __getattribute__(self,key):
        if key in ("Type","LockAspectRatio","PlaceholderFormat","PictureFormat"):
            if key in self.faults:
                self.faults.remove(key)
                raise OSError("missing "+key)
        return object.__getattribute__(self,key)
    def __setattr__(self,key,value):
        if key=="LockAspectRatio":
            fault="ignore restore" if value else "ignore unlock"
            if fault in self.faults:
                self.faults.remove(fault)
                return
        if key in ("Width","Height") and "Width" in vars(self) and self.LockAspectRatio:
            other="Height" if key=="Width" else "Width"
            object.__setattr__(self,other,getattr(self,other)*value/getattr(self,key))
        object.__setattr__(self,key,value)
    def state(self):
        return self.Left,self.Width,self.Height,self.LockAspectRatio

bridge=PowerPointBridge()
src=[Picture("A",10.,100.),Picture("B",70.,100.)]
bridge.get_selected_shapes=lambda:selected(*src)
profiles,_=bridge.capture_selected()
opts=ApplyOptions(location=True,size=True,crop=False)
for label,faults in [
    ("plain",[]),("nested",["Type"]),("group",[]),
    ("silent unlock",["ignore unlock"]),("silent relock",["ignore restore"]),
    ("persistent",["ignore restore"]*2),("read failed",["LockAspectRatio"]),
    ("read + silent relock",["LockAspectRatio","ignore restore"]),
    ("placeholder",["PlaceholderFormat","PictureFormat"]),
    ("filled placeholder",[])]:
    pair=label in ("plain","nested","group","placeholder","filled placeholder")
    a=Picture("first",40.,kind=14 if "placeholder" in label else 13)
    b=Picture("second",40.,kind=11)
    targets=[a,b] if pair else [a]
    before=[p.state() for p in targets]
    a.faults=list(faults)
    selection=selected(*targets)
    if label in ("nested","group"):
        inner=Obj(Type=6,Name="inner",GroupItems=selected(a))
        if label=="group":
            inner.GroupItems.Item=lambda i: (_ for _ in ()).throw(OSError("unreadable group item"))
        selection=selected(Obj(Type=6,Name="outer",GroupItems=selected(inner)),b)
    bridge.get_selected_shapes=lambda:selection
    try:
        count=bridge.apply_to_selected(profiles[:len(targets)],opts)
        status="OK "+str(count)
    except Exception as exc:
        status=str(exc)
    after=[p.state() for p in targets]
    expected=[p.state() for p in src[:len(targets)]] if status.startswith("OK ") else before
    print(label,after,status,"UNEXPLAINED" if after!=expected and "Check them" not in status else "")

# Test both cases through the button handlers too. This time raise on a
# width write after unlocking instead of silently dropping a lock write.
# The first lock read fails only in the combined or read-only case.
from PySide6.QtWidgets import QApplication,QMessageBox
from PySide6.QtCore import QSettings
from GRIM_Backend.reports.image_imprinter import MainWindow
from tempfile import TemporaryDirectory
class Refusal(Picture):
    def __setattr__(self,k,v):
        if k=="Width" and 'faults' in vars(self) and k in self.faults:
            self.faults.remove(k)
            raise OSError("width refused")
        return super().__setattr__(k,v)

app=QApplication([])
with TemporaryDirectory() as td:
    w=MainWindow(settings=QSettings(td+'/ui.ini',QSettings.Format.IniFormat))
    w.show()
    QMessageBox.warning=lambda *args:None
    def click(button,pics):
        w.bridge.get_selected_shapes=lambda:selected(*pics)
        button.click()
        app.processEvents()
        return w.status.text()
    w.chk_crop.setChecked(False)
    for pair,faults in [(True,[]),(True,['PlaceholderFormat']),(True,['PictureFormat']),
                        (True,['PlaceholderFormat','PictureFormat']),
                        (False,[]),(False,['LockAspectRatio']),(False,['Width']),
                        (False,['LockAspectRatio','Width']),
                        (False,['LockAspectRatio','ignore restore'])]:
        click(w.btn_capture,src if pair else src[:1])
        first=Refusal('first',40.,kind=14 if pair else 13)
        pics=[first,Picture('second',40.,kind=11)] if pair else [first]
        before=[p.state() for p in pics]
        first.faults=list(faults)
        status=click(w.btn_apply,pics)
        # Remove unused simulated refusals before observing the final state.
        first.faults.clear()
        after=[p.state() for p in pics]
        expected=[p.state() for p in src[:len(pics)]] if status.startswith("Imprinted") else before
        print("Qt",len(pics),faults,after,status,"MISMATCH" if after!=expected else "ok")
        if not faults:assert after==expected
    w.close()
