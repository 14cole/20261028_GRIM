"""Call Codex's unmodified geometry readers on my literal held.geo and record what they do.
python cx_refusal.py <Codex localcorner directory> <held.geo> <out.json>"""
import sys, json
from pathlib import Path
sys.path.insert(0, sys.argv[1]); rec = {}
import experiment, transmission
for name, fn in (("experiment.read_literal_pec", experiment.read_literal_pec), ("transmission.read_material", transmission.read_material)):
    try: fn(Path(sys.argv[2])); rec[name] = "accepted"
    except BaseException as exc: rec[name] = "refused: " + type(exc).__name__ + ": " + str(exc)
json.dump(rec, open(sys.argv[3], "w"), indent=1); print(rec)
