"""C1. PowerPoint simulated. One named layout and a frozen 8 pt title.
Prediction: one warning when a text edge exceeds a shape edge by 6 pt.
Geometry uses Microsoft Learn PowerPoint.TextRange.Bound{Left,Top,Width,
Height}, Description and Example. Compare right/bottom edges independently
against the spare width and height measured from the inset.
"""
import sys,tempfile
from pathlib import Path
from types import SimpleNamespace as Obj
sys.dont_write_bytecode=True
sys.path.insert(0,sys.argv[1])
from GRIM_Backend.reports import report as r

plan=r.plan_azimuth_slides([r.PlotSpec("x","azimuth_rect","A","x","y",
                           (r.PlotSeries((0.,1.),(1.,2.),"A","blue"),))],
                           slide_titles="Synthetic title")
def one(obj): return Obj(Item=lambda index:obj,Count=1)
def case(left,top,width,height):
    text=Obj(Font=Obj(Size=8.),BoundWidth=width,BoundHeight=height,
             BoundLeft=10+left,BoundTop=2+top)
    frame=Obj(AutoSize=0,VerticalAnchor=1,MarginTop=top,MarginBottom=0,
              MarginLeft=left,MarginRight=0,TextRange=text,WordWrap=-1)
    title=Obj(Left=10.,Top=2.,Width=100.,Height=40.,TextFrame=frame)
    shapes=Obj(Title=title,AddPicture=lambda *args:Obj())
    layout=Obj(Name="Sample",Shapes=shapes)
    master=Obj(Name="Master",CustomLayouts=one(layout))
    slides=Obj(Count=0,AddSlide=lambda *args:Obj(Shapes=shapes))
    ppt=Obj(PageSetup=Obj(SlideWidth=960.,SlideHeight=540.),Slides=slides,
            Designs=one(Obj(Name="Design",SlideMaster=master)),Close=lambda:None,
            SaveAs=lambda path,fmt:Path(path).write_bytes(b"simulated"))
    app=Obj(Presentations=Obj(Open=lambda *a,**kw:ppt))
    with tempfile.TemporaryDirectory() as d:
        root=Path(d)
        bridge=r.PowerPointComBridge(lambda:app,temporary_parent=root)
        template=root/"sample.pptx"
        template.write_bytes(b"simulated")
        image=root/"sample.png"
        image.write_bytes(b"simulated")
        hints=bridge.preflight_template(template,["Sample"])
        result=bridge.write(plan,{(0,0):image},root/"out.pptx",
                      template_path=template,template_layouts={"azimuth_3x2":"Sample"})
    assert text.Text=="Synthetic title"
    right=text.BoundLeft+text.BoundWidth-title.Left-title.Width
    bottom=text.BoundTop+text.BoundHeight-title.Top-title.Height
    assert right==width-(100-left) and bottom==height-(40-top)
    print("right, bottom relative to frame",right,bottom,"expect warning",
          max(right,bottom)>0.5,"preflight",hints,"export",result)
for box in [(0,0,96,36),(0,10,96,36),(10,0,96,36),(0,0,106,36),(0,0,96,46)]:
    case(*box)
