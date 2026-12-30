"""B6, simulated PowerPoint. Equal sources/targets must pair by index.
A failed operation should leave both pictures unchanged or have applied
the exact requested geometry to each one. Run with checkout root argument.
"""
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,sys.argv[1])
from GRIM_Backend.reports import image_imprinter as i
from nth import Run, COM, Bag

def selection(left,right):
    def pic(x,kind):
        return Bag(Type=kind,Name="P",Parent=Bag(SlideIndex=1),
                   Top=x,Left=x,Width=100,Height=100,LockAspectRatio=-1,
                   PictureFormat=Bag(CropLeft=0,CropRight=0,CropTop=0,CropBottom=0))
    pics=[pic(left,13),pic(right,11)]
    group=Bag(Type=6,GroupItems=Bag(Item=lambda n:pics[n-1],Count=len(pics)))
    window=Bag(Selection=Bag(Type=2,ShapeRange=Bag(Item=lambda n:group,Count=1)))
    return Bag(Presentations=Bag(Count=1),ActiveWindow=window),pics

def trial(n):
    run=Run(n)
    bridge=i.PowerPointBridge()
    source,_=selection(5,15)
    target,pics=selection(10,10)
    def workflow():
        bridge.get_ppt_app=lambda:COM(run,source)
        profiles,_=bridge.capture_selected()
        bridge.get_ppt_app=lambda:COM(run,target)
        bridge.apply_to_selected(profiles,i.ApplyOptions())
    try:
        workflow()
        expected=[(5,5,-1),(15,15,-1)]
    except Exception:
        expected=[(10,10,-1)]*2
    def actual():
        return [(p.Left,p.Top,p.LockAspectRatio) for p in pics]
    if actual()!=expected:
        print(n,run.calls[n-1],expected,actual())
    if not n: return len(run.calls)
    assert len(run.calls)>=n
    run.n=0
    source,_=selection(5,15)
    target,pics=selection(10,10)
    workflow()
    assert actual()==[(5,5,-1),(15,15,-1)]

count=trial(0)
print(count,"one-shot failures")
for n in range(1,count+1):trial(n)
