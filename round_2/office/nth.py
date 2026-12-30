"""B6. Inject one OSError before each intercepted operation of a normal run.

Expected before execution: commit a complete result or preserve the old one,
leave no unreported files or presentations, permit a second export afterwards.
Concurrent content isn't ours to replace. PowerPoint, rasterizer and output
bytes are simulated. The exporter, temporary trees and OS publication are real.
Usage: python nth.py checkout [blank layout png inspect races]
"""
import builtins, contextlib, inspect, io, os, sys, tempfile
from pathlib import Path
from types import SimpleNamespace as Bag
from unittest.mock import patch
sys.dont_write_bytecode = True
sys.path.insert(0,sys.argv[1])
from GRIM_Backend.reports import report as r

plan = r.plan_azimuth_slides([r.PlotSpec("1","azimuth_rect","S","x","y",
                              (r.PlotSeries((0.,1.),(2.,3.),"X","red"),))],
                              footer="reference",master_legend=True)
layout = {"azimuth_3x2":"Sample"}
compat = {"overwrite":True} if 'overwrite' in inspect.signature(r.export_powerpoint_report).parameters else {}
def raster(item,path,**kw):
    path.write_bytes(b"simulated")
    return path

class Run:
    def __init__(self, n):
        self.n,self.calls,self.live = n,[],set()
    def tick(self,label):
        self.calls.append(label)
        if len(self.calls)==self.n:
            raise OSError(5,"injected "+label)

    def app(self):
        self.tick("factory")
        def opened(*args,**kw):
            name = len(self.calls)
            self.live.add(name)
            def col(o):
                return Bag(Item=lambda n:o, Count=1)
            def shape(*a):
                text=Bag(Font=Bag(Size=20,Color=Bag()),ParagraphFormat=Bag(),
                         BoundWidth=35, BoundHeight=10)
                frame=Bag(TextRange=text,AutoSize=1,VerticalAnchor=1,
                          MarginTop=1,MarginBottom=1,WordWrap=-1)
                return Bag(TextFrame=frame,Width=800,Height=40,Left=10,Top=0,ZOrder=lambda z:None)
            shapes=Bag(AddTextbox=shape,AddPicture=shape,Title=shape())
            slide=Bag(Shapes=shapes,Delete=lambda:None)
            slides=Bag(Count=int(bool(args)),Add=lambda *a:slide,
                       AddSlide=lambda *a:slide,Item=lambda i:slide)
            master=Bag(Name="Master",CustomLayouts=col(Bag(Name="Sample",Shapes=shapes)))
            return Bag(PageSetup=Bag(SlideWidth=960.,SlideHeight=540.),
                       Designs=col(Bag(Name="Design",SlideMaster=master)), Slides=slides,
                       Close=lambda:self.live.remove(name),
                       SaveAs=lambda p,fmt: Path(p).write_bytes(b"report"))
        return COM(self,Bag(Presentations=Bag(Add=opened,Open=opened)))

    @contextlib.contextmanager
    def files(self):
        # Intercept at the Python boundary including shutil/tempfile internals.
        with contextlib.ExitStack() as ctx:
            for mod, funcs in [
                (os,"open mkdir stat lstat unlink rmdir rename replace scandir readlink remove"),
                (builtins,"open"), (io,"open"), (Path,"write_bytes write_text")]:
                for key in funcs.split():
                    original=getattr(mod,key)
                    def wrap(*args,_call=original,_name=mod.__name__+"."+key,**kw):
                        self.tick(_name)
                        return _call(*args,**kw)
                    ctx.enter_context(patch.object(mod,key,wrap))
            yield

class COM:
    def __init__(self,run,obj):
        self.__dict__.update(run=run,obj=obj)
    def __getattr__(self,key):
        self.run.tick("get "+key)
        attr=getattr(self.obj,key)
        def box(v):
            return COM(self.run,v) if isinstance(v,Bag) else v
        if callable(attr):
            def call(*args,**kw):
                self.run.tick("call "+key)
                return box(attr(*args,**kw))
            return call
        return box(attr)
    def __setattr__(self,key,value):
        self.run.tick("set "+key)
        setattr(self.obj,key,value)

def trial(kind,n):
    run=Run(n)
    with tempfile.TemporaryDirectory() as directory:
        root=Path(directory)
        dest=root/"target.pptx"
        template=root/"input.pptx"
        template.write_bytes(b"template")
        if kind!="new": dest.write_bytes(b"initial")
        bridge=r.PowerPointComBridge(run.app,temporary_parent=root)
        def attempt():
            if kind=="inspect":
                bridge.preflight_template(template,["Sample"])
            elif kind=="png":
                r.export_report_images(plan,root/"images",renderer=raster,legend_renderer=raster)
            else:
                option = dict(template_path=template,template_layouts=layout) if kind=="layout" else {}
                r.export_powerpoint_report(plan,dest,writer=bridge,temporary_parent=root,
                         renderer=raster,legend_renderer=raster,**compat,**option)
        error=""
        try:
            with run.files():
                attempt()
        except Exception as exc:
            error=str(exc)
        if not n and error:
            raise RuntimeError(error)
        actual=dest.read_bytes() if dest.exists() else b""
        expected=b"initial" if error or kind in ("png","inspect") else b"report"
        issues=[]
        if kind=="new" and error: expected=b""
        if actual!=expected or template.read_bytes()!=b"template":
            issues.append("WRONG-OUTPUT")
        if kind=="png" and not error:
            images=root/"images"
            if not (images/"manifest.json").exists() or len(list(images.rglob("*.png")))!=2:
                issues.append("INCOMPLETE")
        allow={template,dest}
        if kind=="png" and not error: allow.add(root/"images")
        for item in root.iterdir():
            if item not in allow:
                if item==root/"images":
                    issues.append("COMMITTED-WITH-ERROR")
                    continue
                issues.append(("named " if str(item) in error else "UNNAMED ")+
                              ("dir" if item.is_dir() else "file")+":"+str(sum(1 for f in item.rglob('*') if f.is_file())))
        if run.live:
            issues.append("LIVE")
        if n:
            detail=run.calls[n-1] if len(run.calls)>=n else "unreached"
            assert detail!="unreached", (kind,n,run.calls)
            if issues or not error:
                print(kind,n,detail," | ",issues,error.replace(directory,"<temp>") if error else "OK")
            # Exercise same bridge in same process and root after every fault.
            if kind=="png" and (root/"images").exists():
                (root/"images").rename(root/"previous")
            run.n=0
            if kind=="new" and dest.exists(): dest.rename(root/"previous")
            attempt()
        if not n:
            print("baseline",kind,"operations",len(run.calls),"filesystem",sum("." in c for c in run.calls))
        return len(run.calls),bool(error),issues

def race():
    for mode in ("different","matched","last moment"):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"demo.pptx"
            path.write_bytes(b"first")
            orig=path.stat()
            replace=os.replace
            def rival():
                other=path.with_name("other")
                other.write_bytes(b"later" if mode=="matched" else b"later version")
                if mode=="matched":
                    os.utime(other,ns=(orig.st_atime_ns,orig.st_mtime_ns))
                replace(other,path)
            class Writer:
                def write(self,plan,rendered,stage,**kw):
                    if mode!="last moment": rival()
                    stage.write_bytes(b"GRIM")
            def publish(src,dst):
                if mode=="last moment": rival()
                return replace(src,dst)
            message="success"
            with patch.object(os,"replace",publish):
                try:
                    r.export_powerpoint_report(plan,path,writer=Writer(),renderer=raster,
                                               legend_renderer=raster,**compat)
                except Exception as exc:
                    message=str(exc)
            print(mode,message,"remaining",path.read_bytes())

for kind in (sys.argv[2:] or ["races","blank","layout","png","inspect","new"]) if __name__=="__main__" else []:
    if kind=="races":
        race()
        continue
    trial(kind,0) # prime font cache before counting
    count,_,issues=trial(kind,0)
    assert not issues,issues
    summary=[trial(kind,n) for n in range(1,count+1)]
    print("TOTAL",kind,count,"raised",sum(s[1] for s in summary),
          "anomalies",sum(bool(s[2]) for s in summary))
