"""Simulated selected shapes for the separate Image Imprinter window."""
from probe import *
from types import SimpleNamespace as Obj
from GRIM_Backend.reports import image_imprinter as tool
# Paired/broadcast x=5 and 15. On failure, restore original x and width.
class Items(list):
    Count=property(len)
    def Item(self,i):return self[i-1]
class Shape:
    Type=13
    LockAspectRatio=-1
    def __init__(self,x):
        self.Left=x
        self.Top=1
        self.Name='test'
        self.Width=100+x
        self.Height=30
        self.PictureFormat=Obj(CropLeft=x/2,CropRight=0,CropTop=0,CropBottom=0)
    def __setattr__(self,key,value):
        if key=='Width' and getattr(self,'locked',False):raise ValueError('width locked')
        if key=='Left' and getattr(self,'reject',False) and value==15:raise ValueError('left refused')
        super().__setattr__(key,value)
win=tool.MainWindow(settings=QSettings(str(Path(tmp.name)/'images.ini'),QSettings.IniFormat))
win.show()
pump()
items=Items([Shape(5),Obj(Type=6,GroupItems=Items([Shape(15),Obj(Type=1)]))])
win.bridge.get_selected_shapes=lambda:items
win.btn_capture.click()
check('group+skip',len(win.captured_profiles),2)
items[:]=[Shape(60),Shape(70)]
win.btn_apply.click()
check('pair',[x.Left for x in items],[5,15])
check('crop',[x.PictureFormat.CropLeft for x in items],[2.5,7.5])
check('lock',[x.LockAspectRatio for x in items],[-1,-1])
items.append(Shape(80))
win.btn_apply.click()
check('broadcast',[x.Width for x in items],[105]*3)
win.chk_size.setChecked(False)
win.chk_crop.setChecked(False)
for locked in (False,True):
    # Location only. Second refuses the location. First can always move.
    # Its width can be read, but in the fault case cannot be written.
    items[:]=[Shape(60),Shape(70)]
    items[0].locked=locked
    items[1].reject=True
    win.btn_apply.click()
    print('lock',locked,win.status.text())
    check('restored left',[x.Left for x in items],[60,70])
    items[0].Left=60
    check('can restore location',items[0].Left,60)
win.btn_clear.click()
check('clear',win.btn_apply.isEnabled(),False)
win.close()
