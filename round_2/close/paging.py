"""B6. Real two-page deck. After a transient PNG write failure, expect
the visible page, navigation controls and cursor to agree. Once writable
again, Next or Previous should work. Rebuilding the deck is a control."""
from lab import *
import builtins
from unittest.mock import patch
p.set_dataset_catalog([("source","A",grid())])
for t in ("ONE","TWO"):
    p.deck_title_edit.setText(t)
    add()
assert p.preview_deck()
def state():
    return (p.page_label.text(),p._current_slide_index+1,
            p.previous_slide_button.isEnabled(),p.next_slide_button.isEnabled(),
            p.export_button.isEnabled())
at_one=state()
assert at_one[1:]==(1,False,True,True)
real=builtins.open
calls=[]
def once(path,mode="r",*a,**kw):
    if not calls and "w" in mode and "preview_" in str(path) and str(path).endswith(".png"):
        calls.append(1)
        raise OSError(28,"temporary disk full")
    return real(path,mode,*a,**kw)
if "collision" in sys.argv:
    directory=Path(p._preview_temp.name)
    obstacle=directory/f"preview_{p._preview_generation:04d}_slide_002_slot_1.png"
    obstacle.mkdir()
    p.next_slide_button.click()
    obstacle.rename(directory/"quarantine")
    assert p._last_error and obstacle.name in p._last_error,p._last_error
else:
    with patch("builtins.open",once):
        p.next_slide_button.click()
    assert calls and "disk full" in p._last_error,(calls,p._last_error)
failure=state()
p.previous_slide_button.click()
p.next_slide_button.click()
retry=state()
print("before",at_one,"failed",failure,"retried",retry)
assert p.preview_deck()
p.next_slide_button.click()
at_two=state()
assert at_two[1:]==(2,True,False,True),at_two
print("rebuilt and next",at_two)
assert retry==at_two,"navigation still stuck after one-shot failure"
