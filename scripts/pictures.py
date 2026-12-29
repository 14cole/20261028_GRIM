"""Image Imprinter stand-in. The first destination's CropLeft can be written
but cannot be read during snapshot. The second rejects its new location.
Also exercise stale capture, selection filters and disabled options."""
from probe import *
from types import SimpleNamespace as Obj
from GRIM_Backend.reports import image_imprinter as tool
class Collection(list):
    Count=property(len)
    def Item(self,i):return self[i-1]
class Picture:
    Type=13
    Name='Art'
    LockAspectRatio=-1
    CropRight=CropTop=CropBottom=0
    def __init__(self,x):
        self.PictureFormat=self
        self.Left=x
        self.Top=x+1
        self.Width=100
        self.Height=50
        self.CropLeft=x/2
    @property
    def CropLeft(self):
        if getattr(self,'busy',False):
            self.busy=False
            raise RuntimeError('temporary busy read')
        return self.left_crop
    @CropLeft.setter
    def CropLeft(self,x):self.left_crop=x
    def __setattr__(self,k,v):
        if k=='Left' and v==10 and getattr(self,'refuse',False):
            raise RuntimeError('rejected move')
        super().__setattr__(k,v)
win=tool.MainWindow(settings=QSettings(str(Path(tmp.name)/'pic.ini'),QSettings.IniFormat))
win.show()
pump()
items=Collection([Picture(10)])
bridge=win.bridge
bridge.get_selected_shapes=lambda:items
win.btn_capture.click()
for miss in (False,True):
    a,b=Picture(60),Picture(70)
    a.busy=miss
    b.refuse=True
    items[:]=[a,b]
    win.btn_apply.click()
    print('after fault',miss,a.Left,a.CropLeft,win.status.text())
    check('unchanged after failed batch',[a.Left,a.CropLeft,b.Left,b.CropLeft],[60,30,70,35])
items[:]=[Obj(Type=1)]
win.btn_capture.click()
print('failed Capture',win.status.text(),'enabled',win.btn_apply.isEnabled())
items[:]=[Picture(80)]
win.btn_apply.click()
print('previous profile after refused capture',items[0].Left,win.status.text())
for box in [win.chk_crop,win.chk_size,win.chk_location]: box.setChecked(False)
check('no options',win.btn_apply.isEnabled(),False)
win.chk_location.setChecked(True)
dup=Picture(1)
dup.Type=14
dup.PlaceholderFormat=Obj(ContainedType=13)
linked=Picture(2)
linked.Type=11
items[:]=[Obj(Type=6,GroupItems=Collection([dup,linked,Obj(Type=1)]))]
win.btn_apply.click()
check('group and linked',[dup.Left,linked.Left,dup.CropLeft,linked.CropLeft],[10,10,.5,1])
print('group status',win.status.text())
win.close()
