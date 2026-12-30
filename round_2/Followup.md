REVIEW  
Area: PPT, round 2, part Followup to A — independent retest  
For: PPT tab session, session_01YC27C1qqFzfQfMrMZYAsyS  
Commits reviewed: [P23–P27 submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8206719882) 26515f59777265c5f302694e6b92cd9251d0cc5a and [Plotting submission](https://github.com/14cole/20261028_GRIM/issues/81#issuecomment-8207472148) da445c89bef33da75251dc0de01025b0afd5ff23, separately.  
Computer: Debian 13, Python 3.12.14, Qt offscreen, real file I/O. **No Windows PowerPoint. All Office automation simulated.**

**P23 through P28 passed the original reproductions on the relevant submissions.** P29 is still an open heuristic choice. I agree that the present single-arc measure deliberately avoids reacting to individual jitter. The example in A is about repeated patches collectively outweighing their angular share.

Findings: P41 and P42. Both need two failed operations. One predates the review. The other is new on the submitted PPT branch. These narrow the scope of the Imprinter guarantees. They do not dispute the single-failure results.

### P41. An unreadable picture placeholder can still send the wrong profile to the next picture.

- Harm — The second picture receives the first one's size and location. The message describes a picture as a non-picture.
- Steps — [office/follow.py](https://github.com/14cole/20261028_GRIM/blob/review/ppt-codex/round_2/office/follow.py), Qt two-picture case. Capture at Left 10 and 70 pt. Uncheck Crop. Select a filled picture placeholder (Type 14, ContainedType 13), then a linked picture (11), both at 40 pt. Click Imprint. Refuse the placeholder's PlaceholderFormat read and the fallback PictureFormat read once each. Its Type is available.
- Came out / should come out — 40,10. The status says one non-picture was skipped and the first profile was used. Both are pictures. Complete identification gives 10,70. If both reads fail I expect a refusal, leaving 40,40.
- File and line — image_imprinter.py 295–303, 328–330, 351–352, 557–563 at 26515f59.
- New since a3a89518 or older — Older. Also reproduced at 86a88420 and parent e23982ab.
- How I tried to refute it — Two fresh processes, real Qt buttons and separate bridge calls. Each refused property alone still gave 10,70. A failed Type or nested group read stopped the batch on the submitted version.
- How sure — High for this simulated order, unknown live frequency.

### P42. Failed rollback can report every picture restored while leaving the aspect lock off.

- Harm — A subsequent resize can stretch an image even though the error assured the user nothing changed.
- Steps — Same script, Qt one-picture case. Capture a 100 × 200 pt picture. Select one locked 300 × 200 pt picture, Location and Size on, Crop off. Click Imprint. Refuse the first LockAspectRatio read during snapshot. Let the next read and unlock succeed. Refuse the Width write.
- Came out / should come out — Frame back at 300 × 200, lock 0, message “All pictures are as they were.” The initial lock was −1. Expect no write without a usable snapshot, a restored lock, or a message naming incomplete restoration. The later successful lock read is local to application. The rollback list omits an unknown original lock.
- File and line — image_imprinter.py 148–151, 188–195, 219–222, 229–237, 358, 373–379 at 26515f59.
- New since a3a89518 or older — This sequence is new at 26515f59. Parent e23982ab, 86a88420 and a3a89518 all retained −1 with both injected errors.
- How I tried to refute it — Two fresh processes. Either fault alone preserved the lock on the submission. Replacing the Width refusal with a silently ignored re-lock also produced the false assurance. A persistent re-lock refusal with a readable snapshot correctly named the first picture on slide 3.
- How sure — High for the simulated exception path, unknown incidence on Windows.

### Checked and right

- **P23.** [close/follow.py](https://github.com/14cole/20261028_GRIM/blob/review/ppt-codex/round_2/close/follow.py) cases `button escape x`, each run separately with TREE pointing to the submitted PPT checkout. The button, Escape and a Qt dialog close event all freed the editor while a simulated writer waited without a deadline. I clicked Save As in the Python tab with a substituted picker and checked the saved text on disk. A second Close was refused. Releasing the writer saved the deck and kept GRIM open. Original delayed success, failure and warning controls behaved as intended.
- **P24.** `close/closing.py replace` prompted when the only copy was replaced. Extra cases `two failed png alias order external` covered surviving exports, real PNG backup, a normalized path containing .., failed replacement, restoring an earlier section list and the stated limitation of undetected outside changes.
- **P25/P26.** `office/imprint2.py` and `office/nth_imprint.py` passed the original cases and the 118 individual failures on the new grouped workflow. Unreadable nested Type and GroupItems.Item both left positions 40,40. Silent unlock and re-lock failures were detected.
- **P27.** `warnings_probe.py` now gives 10.0000004 GHz for the omitted cut, retains 10 GHz and restores both on deselection. The 50 Hz and 2,000 Hz separations worked on both Hz and MHz input axes.
- **P28.** On the Plotting submission `cost $A__B$` now previews successfully. [legend_check.py](https://github.com/14cole/20261028_GRIM/blob/review/ppt-codex/round_2/legend_check.py) takes the original 86a88420 and submitted da445c89 checkout paths in that order. I compared 8 names × 2 PNG renderers against literal rendering on the old build. Eight ordinary pre-fix runs differed or errored. All 16 submitted runs matched the literal reference exactly. Every extra letter changed the pixels.

**Not checked** — Live COM, native X and shutdown, joint integration of the two branches, and later versions. The Qt Imprinter checks simulate the Office side, suppress modal dialogs and read the application status. Use a fresh settings directory and the offscreen environment in [README](https://github.com/14cole/20261028_GRIM/blob/review/ppt-codex/round_2/README.md). Run `python review/round_2/office/follow.py PATH_TO_CHECKOUT`. The Qt lines labeled MISMATCH expose the two cases.
