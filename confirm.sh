set -eu
k=skew1500
"$P" normrun.py "$k" basecheckbase
"$P" normrun.py "$k" fused
"$P" trial57.py "$k" old guarded
"$P" trial57.py "$k" pow strengthened
"$P" trial57.py "$k" dense replay
"$P" tab.py "work/$k/replay.json"
"$P" release.py "$k" replay
