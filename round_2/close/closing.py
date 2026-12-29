"""A3. A closed window must leave a saved deck or a conscious discard.
A blocked exporter should allow recovery. Failure/warning should return to UI,
remaining unsaved script and dataset prompts must run. PNG is sufficient per owner.
Simulated PowerPoint writes only ordered titles, never real Office output.
"""
from lab import *
from threading import Event
case=sys.argv[1]
events=[]
source=grid()
p.set_dataset_catalog([("g","A",source)])
p.deck_title_edit.setText("FROZEN")
add()
target=Path("simulated.pptx")
p.output_edit.setText(str(target))
release=Event()
def exporter(plan,path,**kw):
    if case=="failure":raise RuntimeError("deliberate failure")
    if case=="warning":kw["notes"].append("title outside box")
    if case in ("hang","delay"):
        release.wait()
    Path(path).write_text("\n".join(str(s.title) for s in plan.slides))
    return path
p._exporter=exporter
def warn(_,title,*a):
    events.append(title)
    return QMessageBox.StandardButton.Cancel
def question(_,title,*a):
    events.append(title)
    return QMessageBox.StandardButton.Yes
QMessageBox.warning=warn
QMessageBox.question=question
QFileDialog.getExistingDirectory=lambda *a:os.getcwd()
def on_dialog():
    d=app.activeModalWidget()
    if isinstance(d,QMessageBox):
        events.append(d.windowTitle())
        for b in d.buttons():
            choice="Cancel" if case in ("replace","different","changed","png","cancel") else "Export deck"
            if b.text().replace("&","")==choice:
                b.click()
                return
watch=QTimer()
watch.timeout.connect(on_dialog)
watch.start(20)
def tick():
    if p.job_is_running():
        events.append("timer")
        if case=="delay":release.set()
progress=QTimer()
if case in ("delay","hang"):
    progress.timeout.connect(tick)
    progress.start(100)
    QTimer.singleShot(1700,lambda:print("queued ticks",len(events),"worker",p.job_is_running(),
                                       "visible",w.isVisible(),"cursor",bool(app.overrideCursor()),flush=True))
if case in ("replace","different","changed"):
    assert p.export_report()
    idle()
    assert "FROZEN" in target.read_text()
    if case=="changed":
        p.set_dataset_catalog([("g","B",grid(offset=20))])
        assert "changed" in p.deck_list.item(0).text()
    else:
        if case=="different":p.output_edit.setText("other.pptx")
        p.deck_title_edit.setText("CURRENT")
        preview()
        assert not p._preview_is_deck
        assert p.export_report()
        idle()
        assert "CURRENT" in Path(p.output_edit.text()).read_text()
elif case=="png":
    assert p.export_images()
    idle()
    assert list(Path(".").rglob("*.png"))
elif case=="script":
    w._python_clean_script=w.python_recorder.script
    w.python_recorder._lines.append("# added")
    w.python_recorder._notify()
elif case=="dataset":
    w._add_dataset_row(grid(),"dirty","generated",dirty=True)
start=time.monotonic()
closed=w.close()
print(case,"elapsed",round(time.monotonic()-start,2),"closed",closed,"dialogs",events,
      "frozen file",target.exists() and "FROZEN" in target.read_text(),
      "dirty",getattr(p,"has_unexported_deck",lambda:"absent")(),"error",p._last_error)
if case=="replace":assert not closed,"lost the sole export without a deck prompt"
elif case in ("changed","different","delay","png","ok"): assert closed
else: assert not closed
