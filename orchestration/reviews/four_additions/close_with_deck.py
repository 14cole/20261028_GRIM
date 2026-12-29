"""close_with_deck.py CHECKOUT OUT [CASE ...]: GRIM is closed with a PPT deck in every state, with GRIM's real questions, answered by clicks on their real buttons.
Start: orchestration/cross_review/results/second_round/scripts/run.sh CHECKOUT ../../../../reviews/four_additions/close_with_deck.py CHECKOUT OUT [CASE ...]        each case runs in a process of its own, three at a time"""
import os, re, subprocess, sys, time
from pathlib import Path
CASES = 'never_opened empty stay leave export export_no_file export_bad_folder export_replace_no export_replace_yes export_bad_template exported added_after removed_after moved_after added_and_taken_back plots_only images_only data_changed with_dataset with_dataset_stay while_exporting twice escape many figure other_tabs exported_elsewhere'.split()
if 'CASE' not in os.environ:
    wanted = sys.argv[3:] or CASES; running, out, bad = [], {}, 0
    for name in wanted:
        while sum(r.poll() is None for _n, r in running) >= 3: time.sleep(.05)
        folder = Path(sys.argv[2]).resolve()/name; folder.mkdir(parents=True, exist_ok=True)
        running.append((name, subprocess.Popen([sys.executable, '-W', 'ignore', __file__, sys.argv[1], str(folder)], env=dict(os.environ, CASE=name), stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=folder)))
    for name, r in running:
        text = r.communicate()[0]; bad += text.count('WRONG') + ('END OF CASE' not in text)
        print(f'--- {name}' + ('' if 'END OF CASE' in text else '   DID NOT FINISH') + '\n' + '\n'.join('    '+l for l in text.splitlines() if l.strip() and 'END OF CASE' not in l and 'findfont' not in l), flush=True)
    print('===', len(wanted), 'cases,', bad, 'wrong'); sys.exit(bool(bad))
name = os.environ['CASE']
from PySide6 import QtWidgets
Box = QtWidgets.QMessageBox; kept = {k: Box.__dict__[k] for k in ('exec', 'information', 'warning', 'critical', 'about', 'question') if k in Box.__dict__}; dialog_exec = QtWidgets.QDialog.exec
from win import *
from PySide6.QtCore import QTimer
from PySide6.QtTest import QTest
for k, v in kept.items(): setattr(Box, k, v)
Box.exec = kept.get('exec', dialog_exec)          # the kit answers questions itself; here they are shown
W._confirm_python_script_close = lambda *_: True
ppt = W.ppt_workspace; asked, answers = [], []
def look():
    box = QtWidgets.QApplication.activeModalWidget()
    if not isinstance(box, Box): return
    buttons = {b.text().replace('&', ''): b for b in box.buttons()}; text = ' | '.join(t.strip().replace('\n', ' ') for t in (box.windowTitle(), box.text(), box.informativeText()) if t.strip())
    want = answers.pop(0) if answers else 'cancel|stay|keep|no'
    asked.append(text); print(f'asked: {text}\n   buttons: {list(buttons)}, default {box.defaultButton().text() if box.defaultButton() else None}, Escape {box.escapeButton().text() if box.escapeButton() else None}')
    if want == 'ESCAPE': QTest.keyClick(box, Qt.Key.Key_Escape); print('   answer: Escape'); return
    hit = [b for t, b in buttons.items() if re.search(want, t, re.I)]
    if not hit: print('WRONG no button for', want); QTest.keyClick(box, Qt.Key.Key_Escape); return
    print('   answer:', hit[0].text()); QTest.mouseClick(hit[0], Qt.MouseButton.LeftButton)
timer = QTimer(); timer.timeout.connect(look); timer.start(15)
def tab(label): W.main_tabs.setCurrentIndex([W.main_tabs.tabText(i) for i in range(W.main_tabs.count())].index(label)); p.pump()
def now(): return W.main_tabs.tabText(W.main_tabs.currentIndex())
def section(f=10., kind='azimuth_rect'):
    tab('PPT'); ppt.select_dataset_ids([e for e in list(ppt._catalog)][:1]); ppt.set_plot_kind(kind); ppt.select_frequencies([f] if not isinstance(f, (list, tuple)) else list(f)); p.pump(); ok = ppt.add_plots_to_deck(); p.pump()
    if not ok: print('WRONG the section was not added:', ppt._last_error)
def idle(): p.pump(lambda: not ppt.job_is_running(), what='the export', timeout=40); end = time.time()+.4; [(p.pump(), time.sleep(.01)) for _ in iter(lambda: time.time() < end, False)]
def slides(path):
    try: return int(Path(path).read_text().split()[1]) if Path(path).is_file() else None
    except (UnicodeDecodeError, ValueError, IndexError): return 'no report'
def writer(plan, destination, *rest, template_path=None, overwrite=False, notes=None, **more):
    """stands for PowerPoint, which only Windows has: takes half a second and writes the number of slides"""
    path = Path(destination); time.sleep(.5)
    if template_path and Path(template_path).read_bytes()[:2] != b'PK': raise ValueError('the template can not be read')
    if path.exists() and not overwrite: raise FileExistsError(f'already exists: {path}')
    path.parent.mkdir(parents=True, exist_ok=True); path.write_text(f'slides {len(plan.slides)}'); return str(path)
ppt._exporter = writer
def close(*said, closes, asks=None, tab_=None):
    """close GRIM; `closes` tells whether it may be gone afterward, `asks` how many questions are expected"""
    asked.clear(); answers[:] = said; before = ppt.deck_list.count(); W.close(); idle(); gone = not W.isVisible(); words = f'closed: {gone}, questions: {len(asked)}, tab: {now()}, sections: {ppt.deck_list.count()} (before {before}), status: {ppt.status_label.text()[:110]!r}'
    wrong = gone != closes or (asks is not None and len(asked) != asks) or (tab_ and now() != tab_) or (not gone and ppt.deck_list.count() != before)
    print(('WRONG ' if wrong else '')+words)
OUT = FILES/'deck.pptx'
def export(path=OUT):
    ppt.output_edit.setText(str(path)); ppt.preview_deck(); p.pump(); ppt.export_button.click(); idle(); print(f'exported by hand: {ppt.status_label.text()[:90]!r}, {slides(path)} slides')
EXPORT, LEAVE, STAY = r'export|save', r'without|discard|don.?t|close', r'cancel|stay|keep'
load('vehicle.grim' if Path('vehicle.grim').exists() else FILES/'vehicle.grim')
if name == 'never_opened': close(closes=True, asks=0)
elif name == 'empty': tab('PPT'); ppt.build_preview(); p.pump(); close(closes=True, asks=0)
elif name == 'stay': section(); section(9.); tab('Plotting'); close(STAY, closes=False, asks=1, tab_='PPT'); close(LEAVE, closes=True, asks=1)
elif name == 'leave': section(); close(LEAVE, closes=True, asks=1); print('file written:', OUT.exists())
elif name == 'export': section(); section([8., 9.]); n = sum(len(s.plan.slides) for s in ppt.deck_sections()); ppt.output_edit.setText(str(OUT)); close(EXPORT, closes=True, asks=1); print(('' if slides(OUT) == n else 'WRONG ')+f'slides in the file: {slides(OUT)} of {n}')
elif name == 'export_no_file':
    section(); ppt.output_edit.setText(''); print('(the file box is empty; the next file dialog gives a name)'); p.files.append(FILES/'asked.pptx'); close(EXPORT, closes=(None if False else not W.isVisible())) if False else None
    asked.clear(); answers[:] = [EXPORT]; W.close(); idle(); print(f'closed: {not W.isVisible()}, sections {ppt.deck_list.count()}, status {ppt.status_label.text()[:120]!r}, asked.pptx: {slides(FILES/"asked.pptx")}, file dialogs used: {1-len(p.files)}')
    if not W.isVisible() and slides(FILES/'asked.pptx') is None: print('WRONG closed without an export')
elif name == 'export_bad_folder': section(); ppt.output_edit.setText(str(FILES/'no such folder'/'x'/'deck.pptx')); (FILES/'no such folder').write_text('a file, no folder'); close(EXPORT, closes=False, asks=1, tab_='PPT'); close(LEAVE, closes=True, asks=1)
elif name in ('export_replace_no', 'export_replace_yes'):
    section(); OUT.write_bytes(b'something of the user'); ppt.output_edit.setText(str(OUT)); yes = name.endswith('yes'); close(EXPORT, r'^yes' if yes else r'^no', closes=yes); print('file:', 'kept' if OUT.read_bytes() == b'something of the user' else f'{slides(OUT)} slides')
elif name == 'export_bad_template': section(); ppt.output_edit.setText(str(OUT)); bad = FILES/'template.pptx'; bad.write_bytes(b'no template'); ppt.template_edit.setText(str(bad)); p.pump(); close(EXPORT, closes=False, asks=1); print('file written:', OUT.exists())
elif name == 'exported': section(); export(); close(closes=True, asks=0)
elif name == 'added_after': section(); export(); section(9.); close(STAY, closes=False, asks=1); export(FILES/'second.pptx'); close(closes=True, asks=0)
elif name == 'removed_after': section(); section(9.); export(); ppt.deck_list.setCurrentRow(1); ppt.remove_section_button.click(); p.pump(); close(STAY, closes=False, asks=1); ppt.deck_list.setCurrentRow(0); ppt.remove_section_button.click(); p.pump(); print('(all sections taken out)'); close(closes=True, asks=0)
elif name == 'moved_after':
    section(); section(9.); export(); item = ppt.deck_list.takeItem(1); ppt.deck_list.insertItem(0, item); ppt.deck_list.order_changed.emit(); p.pump(); print([ppt.deck_list.item(i).text() for i in range(2)]); close(STAY, closes=False, asks=1)
    item = ppt.deck_list.takeItem(1); ppt.deck_list.insertItem(0, item); ppt.deck_list.order_changed.emit(); p.pump(); print('(moved back: as exported)', [ppt.deck_list.item(i).text() for i in range(2)]); asked.clear(); answers[:] = [LEAVE]; W.close(); idle(); print('questions:', len(asked), 'closed:', not W.isVisible())
elif name == 'added_and_taken_back': section(); export(); section(9.); ppt.deck_list.setCurrentRow(1); ppt.remove_section_button.click(); p.pump(); asked.clear(); answers[:] = [LEAVE]; W.close(); idle(); print('as exported again. questions:', len(asked), 'closed:', not W.isVisible())
elif name == 'plots_only':
    section(); ppt.build_preview(); p.pump(); ppt.output_edit.setText(str(OUT)); print('button:', ppt.export_button.text()); ppt.export_button.click(); idle(); print('status:', ppt.status_label.text()[:80], slides(OUT)); close(STAY, closes=False, asks=1)
elif name == 'images_only': section(); ppt.preview_deck(); p.files.append(FILES); ppt.export_images_button.click(); idle(); print('status:', ppt.status_label.text()[:60]); asked.clear(); answers[:] = [LEAVE]; W.close(); idle(); print('after PNG images of the deck. questions:', len(asked), 'closed:', not W.isVisible())
elif name == 'data_changed': section(); export(); tab('Plotting'); W.table.item(0, 0).setText('another name'); p.pump(); tab('PPT'); print(ppt.deck_list.item(0).text()); asked.clear(); answers[:] = [LEAVE, LEAVE]; W.close(); idle(); print('exported, then the data changed. questions:', len(asked), 'closed:', not W.isVisible())
elif name in ('with_dataset', 'with_dataset_stay'):
    load(FILES/'po_coated.grim'); pick(0, 1); W.btn_coherent_add.click(); wait(); print('unsaved datasets:', len(W._dirty_dataset_rows())); section()
    if name == 'with_dataset': close(LEAVE, r'discard', closes=True, asks=2)
    else: close(LEAVE, r'cancel', closes=False, asks=2); print('(once more)'); close(LEAVE, r'discard', closes=True, asks=2)
elif name == 'while_exporting':
    section([8., 8.5, 9., 9.5, 10., 11., 12.]); ppt.output_edit.setText(str(OUT)); ppt.preview_deck(); p.pump(); ppt.export_button.click(); print('running:', ppt.job_is_running()); close(r'ok', closes=False, asks=1); print('after the export:'); close(closes=True, asks=0)
elif name == 'twice':
    section([8., 8.5, 9., 9.5, 10., 11., 12.]); ppt.output_edit.setText(str(OUT)); asked.clear(); answers[:] = [EXPORT, r'ok|cancel|stay']; W.close(); print('visible right after the answer:', W.isVisible(), 'running:', ppt.job_is_running(), 'deck buttons:', ppt.add_to_deck_button.isEnabled(), ppt.remove_section_button.isEnabled())
    if W.isVisible(): W.close(); print('closed once more while it runs:', not W.isVisible(), 'questions:', len(asked))
    idle(); print('in the end closed:', not W.isVisible(), 'slides:', slides(OUT))
    if slides(OUT) is None: print('WRONG no file')
elif name == 'escape': section(); close('ESCAPE', closes=False, asks=1); close(LEAVE, closes=True, asks=1)
elif name == 'many': [section(f) for f in (8., 9., 10., 11., 12.)]; section([8., 9.]); n = sum(len(s.plan.slides) for s in ppt.deck_sections()); print('slides in the deck:', n); close(STAY, closes=False, asks=1); print(('' if str(n) in ' '.join(asked) else 'WRONG ')+'the question names the number of slides')
elif name == 'figure': pick(0, pols='VV', el=0.); W._plot_controls_by_tab['plotting']['waterfall'].click(); wait(); tab('PPT'); ppt.add_figure_to_deck('plotting'); p.pump(); print([ppt.deck_list.item(i).text() for i in range(ppt.deck_list.count())]); ppt.output_edit.setText(str(OUT)); close(EXPORT, closes=True, asks=1); print('slides in the file:', slides(OUT))
elif name == 'other_tabs':
    section(); g = W.ghost_integration; tab('GHOST'); g.workspace.geometry_tab._set_dirty(True); p.pump(); close(r'discard|without|don.?t', LEAVE, closes=True, asks=2)
elif name == 'exported_elsewhere': section(); export(); OUT.unlink(); print('(the exported file was deleted)'); close(closes=True, asks=0)
for problem in p.problems: print('PROBLEM', problem['where'], problem['error'][:200])
print('END OF CASE'); leave(0)
