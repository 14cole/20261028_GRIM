"""Two vehicles in one folder, in GRIM's window: Save as, change, back, delete, move."""
import sys, os
from probe_kit import Probe, leave
p=Probe('w',paths=('tools/GHOST',),limit=100)
from assembly_lab import *
import csv as csvmod, filecmp
work=p.work/"job"; work.mkdir()
for f in ("rocket.grim","rocket.stl","fastener.csv","fastener.grim","seam.csv","seam.grim"): shutil.copy(W/"ex"/f,work/f)
window=p.window(); tabs=window.main_tabs
tabs.setCurrentIndex(next(i for i in range(tabs.count()) if 'Assembly' in tabs.tabText(i))); p.pump()
panel=window.feature_assembly_panel; failures=[]; panel.build_failed.connect(lambda m: failures.append(m))
def settle(until=None,t=60):
    p.pump(); p.pump(lambda: not panel.job_is_running() and not panel._geometry_preview_pending and (until is None or until()),timeout=t); p.pump()
def say(*a): print(*a,flush=True)
def status(): return panel.status_label.text().replace(str(work),"")
def picker(pick,path): pick.set_path(str(path)); pick.editing_finished.emit(); settle()
def add_line(csvname,name): panel.add_line(dict(response=str(work/"seam.grim"),points_csv=str(work/csvname),without_gap="",name=name,mirror=False,flip_drawing=False,slant_correction=True,onto_surface=False)); settle()
def add_part(csvname,name): panel.add_part(dict(response=str(work/"fastener.grim"),points_csv=str(work/csvname),without_gap="",mirror=False,name=name,onto_surface=False,stand_up=False)); settle()
def save_as(name): p.files.append(work/name); panel.save_vehicle_as_action.trigger(); settle()
def save(): panel.save_vehicle_action.trigger(); settle()
def openv(name): p.files.append(work/name); panel.open_vehicle_action.trigger(); settle()
def rows(kind):
    f=getattr(panel.model.values,kind+"_locations_csv")
    if not f: return f,None
    if not os.path.exists(f): return Path(f).name,'GONE'
    with open(f) as s: r=list(csvmod.reader(s))[1:]
    return Path(f).name,sorted({x[1] for x in r}),len(r)
def state(title): say(title,"| title:",panel.vehicle_title.text(),"| points",rows("point"),"| lines",rows("line"),"|",status()[:150])
def listing(): return sorted(f.name for f in work.iterdir() if ("assembly" in f.name or "vehicle" in f.name or f.name[0] in "ABC") and not f.name.startswith("."))
def build():
    failures.clear(); out=Path(panel.output_picker.path()); before=out.stat().st_mtime_ns if out.exists() else 0
    if not panel.build_button.isEnabled(): return "BUILD DISABLED: "+panel.next_step_label.text()
    panel.build_button.click()
    try: settle(lambda: failures or (out.exists() and out.stat().st_mtime_ns!=before and not panel.job_is_running()),30)
    except TimeoutError: return "TIMEOUT "+status()
    for _ in range(20): settle(); time.sleep(.01)
    return failures[-1] if failures else "built "+out.name
