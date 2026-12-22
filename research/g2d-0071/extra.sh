set -eu
"$P" base/suite.py built stock >logs/test-built 2>&1
"$P" q/compiled.py >logs/installed 2>&1
