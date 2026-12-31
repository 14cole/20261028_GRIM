"""Keep test names and summary. Exclude system paths and Qt font warnings."""

import re
import sys
from pathlib import Path


def save(log, stage):
    text = Path(log).read_text()
    tests = re.findall(
        r"^test_\w+ \((GRIM_Backend\.tests\.[^)]*)\)", text, re.MULTILINE
    )
    count, seconds = re.findall(r"^Ran (\d+) tests in ([0-9.]+)s$", text, re.MULTILINE)[
        0
    ]
    assert len(set(tests)) == len(tests) == int(count) and text.rstrip().endswith("OK")
    assert "test_idle_mesh_replaced_removed_and_recreated" in text
    assert "test_replacement_during_full_wave_trial" in text
    summary = f"{stage} | {count} tests in {seconds} s | OK"
    print(summary)
    (Path(__file__).resolve().parent / "data/handoff" / stage / "tests.txt").write_text(
        summary + "\n\n" + "\n".join(tests) + "\n"
    )


if __name__ == "__main__":
    save(*sys.argv[1:])
