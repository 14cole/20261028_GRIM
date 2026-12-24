# UPD-051 and UPD-052: axis numbers of narrow ISAR panels, and the mark of estimated bodies

**Both right, merged on 2026-12-24.**

- **UPD-051.** `axis_numbers.py` opens the real window with random sectors, sizes, units and zooms. No numbers touch on any axis, every axis has at least one, and where Matplotlib's own numbers have room they are kept. With Matplotlib's own choice two thirds of the axes in these narrow panels would have had numbers that touch.
- **UPD-052.** `estimate_mark.py CHECKOUT` gives random inputs of every operation that the suite's own tests call a mark, and follows it. Every result with samples of a marked input carries the mark, no other result does, and no input is changed.
