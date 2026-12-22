set -eu
"$P" base/suite.py stock stock >logs/stock-suite 2>&1
"$P" base/suite.py shared both >logs/shared-suite 2>&1
