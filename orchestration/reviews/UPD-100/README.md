# UPD-100: no warning about the azimuth steps

Commit `617635c3` of the Assembly session, on top of UPD-093 and 095 to 099, and `f204751b` with the corrections for these.

**State: right.** The owner asked for it on 2026-12-26, because they know at which angles the peaks lie. The corrections are described in `../UPD-093/README.md`, `../UPD-097/README.md` and `../UPD-099/README.md`.

| Check | Result |
|---|---|
| A finned rocket solved before and after, at 1 and 3 GHz, 36 azimuths and two elevations | The same levels to the last bit. Only the warning is gone from the file |
| Other warnings of a result, such as a body of few wavelengths or holes in the mesh | Still there |
| The rule for the steps in `estimate_advice.py` | Nothing else used it |
| The formula in the guide, 8.6 / (width in meters × frequency in GHz) degrees | Right: half a wavelength over the width |
| The three tests that are gone | They tested the advice that is gone |

A result that was solved before this update keeps the warning that is saved in its file, until the body is solved again.
