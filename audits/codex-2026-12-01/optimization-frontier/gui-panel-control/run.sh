set -eu
test "$#" = 2 || { echo 'Usage: bash run.sh /path/to/3087561 /new/output'; exit 1; }
main=$(realpath "$1")
out=$(realpath -m "$2")
here=$(cd "$(dirname "$0")" && pwd)
test ! -e "$out" || { echo 'Supply an unused output directory for fresh traces.'; exit 1; }
for body in hex faceted; do
  case "$body" in hex) control=results;; faceted) control=faceted;; esac
  for run in gui api; do
    case "$run" in gui) name="gui-$body"; worker=1;; api) name=$control; worker='';; esac
    mkdir -p "$out/$name"
    GHOST_PANEL_PROBE="$out/$name" GUI_WORKER_ENTRY="$worker" GUI_PANEL_FIXTURE="$body" \
      OPENBLAS_NUM_THREADS=1 PYTHONPATH="$here:$main/tools/GHOST" python "$here/gui_run.py"
    python "$here/score.py" "$out/$name"
  done
done
