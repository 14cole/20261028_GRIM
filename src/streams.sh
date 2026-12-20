set -eu
export PYTHONPATH="$G:$A/src"
export TRIAL_TREE="$(cd "$G/../..";pwd)"
"$P" src/streams.py weak_850_780
