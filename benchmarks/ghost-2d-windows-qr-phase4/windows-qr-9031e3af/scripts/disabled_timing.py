"""Additional negative comparisons, independent of the primary timed pairs."""

from timing import CONTRASTS, schedule


def build():
    labels = []
    for m in ("s", "t", "w"):
        before, disabled, active = f"{m}-auto", f"{m}-idle", f"{m}-qr"
        entries = {m + "NoRHS": (f"{m}-off", f"{m}-qroff")}
        if m != "w":
            entries.update({m + "Disable": (before, disabled), m + "Enable": (disabled, active)})
        if m == "w":
            entries["offDisable"] = ("w-off", "w-idleoff")
        CONTRASTS.update(entries)
        labels.extend(entries)
    schedule("28-switches", [(k, label, 4) for k in ("main1", "main4") for label in labels])
    schedule("29-nineidle", [("air9t4", k, 4) for k in ("sDisable", "disabled")])


if __name__ == "__main__":
    build()
