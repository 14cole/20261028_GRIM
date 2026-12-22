set -eu
"$P" q/checks.py review >logs/adversarial 2>&1
"$P" q/checks.py wide >logs/wide 2>&1
"$P" q/aux.py >logs/multi 2>&1
bash q/corroborate.sh >logs/physics 2>&1
