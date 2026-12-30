"""closing_cases.py CHECKOUT OUT [CASE ...]: the 27 cases of ../four_additions/close_with_deck.py (GRIM is closed with a PPT deck in every state, real questions, real buttons), and those of UPD-245: a later export has replaced the file or the PNG folder with the deck; PowerPoint fails at once or late, or doesn't answer and "Keep GRIM open", Escape or the X end the wait.
Start: orchestration/cross_review/results/second_round/scripts/run.sh CHECKOUT ../../../../reviews/UPD-245/closing_cases.py CHECKOUT OUT [CASE ...]"""
import os
here = os.path.dirname(os.path.abspath(__file__)); old = os.path.join(here, '..', 'four_additions', 'close_with_deck.py'); text = open(old, encoding='utf-8').read()
def change(a, b):
    global text
    assert text.count(a) == 1, (a[:60], text.count(a)); text = text.replace(a, b)
new = 'replaced_by_plots replaced_by_other_deck two_files png_replaced folder_and_file fails_at_once fails_late quick hang_keep hang_escape hang_x hang_close_again hang_then_fails'
change("resolve()/name;", "resolve()/f'{name}_{time.time_ns() // 10**6 % 10**8}';")          # never into the files of an earlier run
change("CASES = '", f"CASES = '{new} "); change("wanted = sys.argv[3:] or CASES", "wanted = sys.argv[3:] or (CASES if isinstance(CASES, list) else CASES.split())")
change("    if not isinstance(box, Box): return\n", """    if not isinstance(box, Box): return
    if box.windowTitle() == 'Exporting PPT Deck':          # goes away by itself, unless the case wants something else
        if box is not waited[0]: waited[:] = [box, time.time()]; print('message:', box.text().replace('\\n', ' '), '| buttons:', [b.text() for b in box.buttons()])
        if time.time()-waited[1] < .6 or not wait_way: return
        way = wait_way.pop(0); print('   answer to the message:', way)
        if way == 'keep': QTest.mouseClick(box.buttons()[0], Qt.MouseButton.LeftButton)
        elif way == 'escape': QTest.keyClick(box, Qt.Key.Key_Escape)
        else: box.close()
        return
""")
change("timer = QTimer()", "waited, wait_way, slow = [None, 0.], [], [.5, None]\ntimer = QTimer()")
change("path = Path(destination); time.sleep(.5)", "path = Path(destination); time.sleep(slow[0])\n    if slow[1]: raise RuntimeError(slow[1])")
change("for problem in p.problems:", """elif name == 'replaced_by_plots':
    section(); export(); ppt.build_preview(); p.pump(); p.files.append(OUT); ppt.output_edit.setText(str(OUT)); answers[:] = [r'^yes|replace|overwrite']; ppt.export_button.click(); idle(); print('plots written over the deck:', ppt.status_label.text()[:80]); close(STAY, closes=False, asks=1, tab_='PPT'); answers[:] = [r'^yes']; export(); close(closes=True, asks=0)
elif name == 'replaced_by_other_deck':
    section(); section(9.); export(); ppt.deck_list.setCurrentRow(1); ppt.remove_section_button.click(); p.pump(); answers[:] = [r'^yes|replace']; export(); section(9.); close(STAY, closes=False, asks=1); print('(the file holds one slide, the deck two)'); close(LEAVE, closes=True, asks=1)
elif name == 'two_files':
    section(); export(); export(FILES/'copy.pptx'); ppt.build_preview(); p.pump(); ppt.output_edit.setText(str(OUT)); answers[:] = [r'^yes|replace']; ppt.export_button.click(); idle(); print('(one file replaced by plots, the copy still holds the deck)'); close(closes=True, asks=0)
elif name in ('png_replaced', 'folder_and_file'):
    section(); ppt.preview_deck(); p.files.append(FILES); ppt.export_images_button.click(); idle(); print('status:', ppt.status_label.text()[:60])
    if name == 'folder_and_file': export()
    ppt.build_preview(); p.pump(); p.files.append(FILES); answers[:] = [r'^yes|replace']; ppt.export_images_button.click(); idle(); print('plots into the same folder:', ppt.status_label.text()[:80]); close(closes=True, asks=0); print('(each PNG export makes a folder of its own, so nothing was replaced)')
elif name in ('fails_at_once', 'fails_late'):
    section(); ppt.output_edit.setText(str(OUT)); slow[:] = [0. if name == 'fails_at_once' else 1.5, 'PowerPoint is not there']; start = time.time(); close(EXPORT, closes=False, asks=None, tab_='PPT'); print(f'after {time.time()-start:.1f} s; deck kept: {ppt.deck_list.count()}'); slow[:] = [0., None]; close(EXPORT, closes=True, asks=None); print('slides in the file:', slides(OUT))
elif name == 'quick':
    section(); bad = 0; slow[:] = [0., None]
    for k in range(25):
        slow[1] = 'fails' if k % 2 else None; ppt.output_edit.setText(str(FILES/f'quick{k}.pptx')); ppt._exported_decks.clear() if hasattr(ppt, '_exported_decks') else None; start = time.time(); answer = ppt._export_deck_and_wait(*([W] if hasattr(ppt, '_exported_decks') else [])); idle(); bad += answer != (k % 2 == 0) or time.time()-start > 5
    print('WRONG' if bad else 'right', bad, 'of 25 waits that ended wrong or late'); W.hide()
elif name.startswith('hang'):
    section(); ppt.output_edit.setText(str(OUT)); slow[:] = [6., 'gave up' if name == 'hang_then_fails' else None]; wait_way[:] = [dict(hang_escape='escape', hang_x='x').get(name, 'keep')]; asked.clear(); answers[:] = [EXPORT]; start = time.time(); W.close(); print(f'back after {time.time()-start:.1f} s, GRIM visible: {W.isVisible()}, export still runs: {ppt.job_is_running()}'); print('WRONG' if not W.isVisible() or not ppt.job_is_running() else 'right')
    tab('Plotting'); pick(0, pols='VV', el=0.); W._plot_controls_by_tab['plotting']['waterfall'].click(); wait(); print('a plot can be drawn meanwhile:', ppt.job_is_running(), W.status.currentMessage()[:60] if hasattr(W.status, 'currentMessage') else '')
    if name == 'hang_close_again': answers[:] = [r'ok']; asked.clear(); W.close(); print('closed once more while it runs:', not W.isVisible(), asked); print('WRONG' if not W.isVisible() else 'right')
    idle(); print('the export ended:', ppt.status_label.text()[:70], slides(OUT)); close(*([LEAVE] if name == 'hang_then_fails' else []), closes=True, asks=1 if name == 'hang_then_fails' else 0)
for problem in p.problems:""")
exec(compile(text, os.path.abspath(__file__), 'exec'))
