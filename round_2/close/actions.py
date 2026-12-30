"""B4. Model by ordered Python containers. Specs before run:
All loaded datasets are checked. Names and linear power freeze at Add. A rename,
grid replacement or removal marks affected sections. Deck exports remember only
the precise ordered section IDs, successful current-only exports use new paths,
failures don't count, and Close asks exactly for nonempty unsaved sequences.
Render surface and Office simulated. Catalog interface, tabs, thread, prompt,
selection, list moves, section plans and preview generation are real.
Optional arguments seed and action count. No external files except private scratch.
"""
from lab import *
from collections import Counter
import random
seed=int(sys.argv[1]) if len(sys.argv)>1 else 603
rng=random.Random(seed)
count=int(sys.argv[2]) if len(sys.argv)>2 else 3000
rows={}
ids=[]
deck=[]
saved=()
def mark():
    return tuple(v[0] for v in deck)
def dirty():
    return bool(deck) and saved!=mark()
def snapshot():
    return tuple((key,rows[key][0],rows[key][1]) for key in ids)
def catalog():
    return [(key,title,g) for key,(title,level,g) in rows.items()]
def check_slides(slides,wanted):
    assert len(slides)==len(wanted)
    for slide,(title,copy) in zip(slides,wanted):
        assert slide.title.split(" — ")[0]==title,(slide.title,title)
        assert len(slide.plots)==1
        series=slide.plots[0].plot.series
        assert [s.label for s in series]==[name for key,name,level in copy]
        for s,(_,_,level) in zip(series,copy):
            assert abs(s.y[s.x.index(0.)]-level)<1e-5
def check_all():
    assert p.dataset_ids_in_order()==tuple(ids)
    assert p.selected_dataset_ids()==tuple(ids)
    assert len(p.deck_sections())==len(deck)
    for i,(section,wanted) in enumerate(zip(p.deck_sections(),deck)):
        check_slides(section.plan.slides,[wanted])
        stale=any(key not in rows or rows[key][:2]!=(name,level) for key,name,level in wanted[1])
        assert stale==("data changed" in p.deck_list.item(i).text())
    assert p.has_unexported_deck()==dirty()
    if p._preview_is_deck:
        check_slides(p._preview_plan.slides,deck)
def emit(plan,path,**kw):
    sent.append(plan)
    if fail:raise OSError("simulated unavailable output")
    return path
p._exporter=emit
p.preview_canvas.render_slide=lambda *a,**kw:None
w._dataset_catalog=catalog
# Prevent actual exit even after the clean deck check passes.
w._confirm_python_script_close=lambda:False
prompts=[]
def cancel(d):
    prompts.append(d.windowTitle())
    d.button(QMessageBox.StandardButton.Cancel).click()
    return 0
QMessageBox.exec=cancel
kinds=Counter()
history=[]
def action(i):
    global saved,fail,sent
    choices=["close","tab","load"]
    if ids:
        choices+=["rename","change","delete","preview","current","add","add"]
    if deck:
        choices+=["remove","remove","move","deck","fail","export"]
    if len(ids)>=5:choices.remove("load")
    if len(deck)>10:choices=["remove"]
    act=rng.choice(choices)
    kinds[act]+=1
    history.append(act)
    key=rng.choice(ids) if ids else None
    if act in ("load","change","rename","delete"):
        if act=="delete":
            ids.remove(key)
            del rows[key]
        else:
            if act=="load":
                key=f"g{i}"
                ids.append(key)
            name=f"row{i}" if act!="change" else rows[key][0]
            level=i/100
            rows[key]=(name,level,grid(offset=level)) if act!="rename" else (name,*rows[key][1:])
        p.set_dataset_catalog(catalog())
    if act=="tab":
        w.main_tabs.setCurrentWidget(w.tab_python)
        w.main_tabs.setCurrentWidget(p)
    if act=="add":
        title=f"item{i}"
        p.deck_title_edit.setText(title)
        add()
        deck.append((title,snapshot()))
    if act=="remove":
        j=rng.randrange(len(deck))
        del deck[j]
        p.deck_list.clearSelection()
        p.deck_list.item(j).setSelected(True)
        p.remove_selected_sections()
    if act=="move":
        j,k=rng.randrange(len(deck)),rng.randrange(len(deck))
        deck.insert(k,deck.pop(j))
        changed=p.deck_list.move_rows_to_insertion([j],k+int(k>j))
        if changed:p.deck_list.order_changed.emit()
    if act=="deck":assert p.preview_deck()
    if act in ("preview","current"):
        title=f"new{i}"
        p.deck_title_edit.setText(title)
        preview()
        check_slides(p._preview_plan.slides,[(title,snapshot())])
    if act in ("fail","export","current"):
        as_deck=act!="current"
        if as_deck:assert p.preview_deck()
        p.output_edit.setText(f"out{i}.pptx")
        sent=[]
        fail=act=="fail"
        assert p.export_report()
        idle()
        assert len(sent)==1
        check_slides(sent[0].slides,deck if as_deck else [(title,snapshot())])
        if fail:assert "unavailable" in p._last_error
        elif as_deck:saved=mark()
    if act=="close":
        prompts.clear()
        assert not w.close()
        assert prompts==(["Unexported PPT Deck"] if dirty() else []),prompts
    check_all()
    if i%50==0:app.processEvents()
for i in range(count):
    try:action(i)
    except Exception:
        print("replay seed and count",seed,i+1,"recent",history[-10:])
        raise
    if (i+1)%500==0:print(i+1,kinds,flush=True)
# Controls: scramble section identity, then spoil a single dB expectation.
if not deck:print("repeat with non-empty final deck for controls")
else:
    title,copy=deck[0]
    key,name,level=copy[0]
    for wrong in [(title+"!",copy),(title,((key,name,level+.1),*copy[1:]))]:
        try:check_slides(p.deck_sections()[0].plan.slides,[wrong])
        except AssertionError:continue
        raise AssertionError("control passed")
    print("controls rejected")
print(seed,kinds)
