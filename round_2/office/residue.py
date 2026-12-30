"""Minimal B6 cleanup cases with real PNGs. PowerPoint is simulated.
Expected: name files left in temporary storage. Once a successful rename
has committed the complete PNG set, do not signal an ordinary failure.
Run with a checkout path. Change nothing outside the disposable root.
"""
import inspect, json, os, sys, tempfile
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True
sys.path.insert(0,sys.argv[1])
from PIL import Image
from GRIM_Backend.reports import report as r

plan=r.plan_azimuth_slides([r.PlotSpec("series","azimuth_rect","A","x","y",
                (r.PlotSeries((0.,1.),(2.,3.),"X","red"),))])
class Writer:
    def write(self,plan,rendered,stage,**kw):
        with Image.open(rendered[0,0]) as img: img.verify()
        stage.write_bytes(b"simulated")
for fault in ("none","unlink","lstat"):
    with tempfile.TemporaryDirectory() as root:
        output=Path(root)/"images"
        seen=[]
        def unlink(path,*args,**kw):
            if not seen and fault=="unlink" and str(path).endswith(".png"):
                seen.append("unlink PNG")
                raise OSError(5,"single unlink failure")
            return real_unlink(path,*args,**kw)
        def lstat(path,*args,**kw):
            if not seen and fault=="lstat" and output.is_dir() and ".grim-images-" in str(path):
                seen.append("lstat after commit")
                raise OSError(5,"single lstat failure")
            return real_lstat(path,*args,**kw)
        real_unlink,real_lstat=os.unlink,os.lstat
        notes=[]
        extra={"notes":notes} if "notes" in inspect.signature(r.export_powerpoint_report).parameters else {}
        status="success"
        with patch.object(os,"unlink",unlink),patch.object(os,"lstat",lstat):
            r.export_powerpoint_report(plan,Path(root)/"deck.pptx",writer=Writer(),
                                       temporary_parent=root,**extra)
            try:
                r.export_report_images(plan,output)
            except OSError as exc:
                status=str(exc).split(": ")[0]
        record=json.loads((output/"manifest.json").read_text())
        assert record["plot_count"]==1
        path=output/record["slides"][0]["plots"][0]["relative_path"]
        with Image.open(path) as img: img.verify()
        leftovers=[]
        for path in Path(root).glob("grim-ppt-*/**/*.png"):
            with Image.open(path) as img: img.verify()
            leftovers.append(path.name)
        print(fault,seen,"PPT notes",notes,"private PNGs",len(leftovers),
              "PNG status",status,"manifest and public PNG verified")
        assert bool(seen)==(fault!="none")
        if fault=="none": assert not leftovers and status=="success"
