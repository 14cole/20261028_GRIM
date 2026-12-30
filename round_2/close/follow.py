"""P23/P24 follow-up. TREE=... venv/bin/python round_2/close/follow.py CASE
Simulated PowerPoint, actual Qt controls and worker. Before testing:
button, escape, x should release Close without stopping a blocked worker.
Only a successful replacement of the last deck output should restore a prompt.
Cases two, failed, png, alias, order, external distinguish kinds of changes.
"""
from lab import *
from threading import Event
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
case=sys.argv[1]
source=grid()
p.set_dataset_catalog([("one","One",source)])
p.deck_title_edit.setText("A-FROZEN")
add()
gate,entered=Event(),Event()
blocked=case in {"button","escape","x"}
fail=False
initial=Path("a.pptx")
p.output_edit.setText(str(initial))
def writer(plan,path,**kw):
    entered.set()
    if blocked:gate.wait()
    if fail:raise OSError("controlled write failure")
    Path(path).write_text("\n".join(s.title for s in plan.slides))
    return path
p._exporter=writer
QFileDialog.getExistingDirectory=lambda *a:os.getcwd()
dialogs=[]
def drive():
    d=app.activeModalWidget()
    if not isinstance(d,QMessageBox):return
    title=d.windowTitle()
    if title=="Exporting PPT Deck" and not entered.is_set():return
    dialogs.append(title)
    if title=="Exporting PPT Deck":
        if case=="escape":QTest.keyClick(d,Qt.Key.Key_Escape);return
        if case=="x":d.close();return
        text="Keep GRIM open"
    elif title=="Unexported PPT Deck":text="Export deck" if blocked else "Cancel"
    elif title.startswith("Replace existing"):text="Yes"
    else:text="OK"
    for b in d.buttons():
        if b.text().replace("&","")==text:
            QTest.mouseClick(b,Qt.MouseButton.LeftButton)
            return
watch=QTimer()
watch.timeout.connect(drive)
watch.start(25)
def export(path):
    p.output_edit.setText(str(path))
    assert p.export_report()
    idle()
    assert bool(p._last_error)==fail
def current():
    p.deck_title_edit.setText("B-CURRENT")
    preview()
    assert not p._preview_is_deck
if blocked:
    try:
        closed=w.close()
        assert not closed and entered.is_set() and p.job_is_running()
        assert not initial.exists() and w.isVisible() and not app.activeModalWidget()
        index=w.main_tabs.indexOf(w.tab_python)
        w.main_tabs.setCurrentIndex(index)
        QTest.qWait(100)
        assert w.main_tabs.currentWidget()==w.tab_python and w.tab_python.isEnabled()
        QFileDialog.getSaveFileName=lambda *a:("other-work.py","")
        QTest.mouseClick(w.btn_python_save,Qt.MouseButton.LeftButton)
        assert Path("other-work.py").read_text()==w.python_recorder.script
        assert not w.close() and "Report Export Still Running" in dialogs
        assert p.job_is_running() and not initial.exists()
    finally:
        gate.set()
        idle()
    assert w.isVisible() and "A-FROZEN" in initial.read_text()
    assert not p.has_unexported_deck()
    assert w.close()
else:
    export(initial)
    assert "A-FROZEN" in initial.read_text() and not p.has_unexported_deck()
    other=Path("b.pptx")
    if case=="order":
        p.deck_title_edit.setText("SECOND")
        add()
        export(other)
        p.deck_list.item(1).setSelected(True)
        p.remove_selected_sections()
        assert len(p.deck_sections())==1 and "A-FROZEN" in initial.read_text()
    elif case=="external":
        initial.rename(other)
        other.write_text("externally changed")
        print("external removal, dirty",p.has_unexported_deck())
    else:
        if case=="two":export(other)
        if case=="png":
            assert p.export_images()
            idle()
            assert list(Path(".").rglob("*.png")) and not p._last_error
        current()
        fail=case=="failed"
        Path("sub").mkdir()
        export("sub/../a.pptx" if case=="alias" else initial)
        assert ("A-FROZEN" in initial.read_text())==fail
        if case=="two":
            assert not p.has_unexported_deck() and "A-FROZEN" in other.read_text()
            export(other)
            assert "B-CURRENT" in other.read_text()
    expect=case in ("alias","two")
    assert p.has_unexported_deck()==expect
    closed=w.close()
    assert closed!=expect and ("Unexported PPT Deck" in dialogs)==expect
print(case,dialogs,"pass")
