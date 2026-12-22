# untimed checks after the timing sets, one 4-thread or up to three 1-thread processes at a time
cd "$(dirname "$0")"; while pgrep -f "^bash b[23].sh" >/dev/null; do sleep 5; done
export OPENBLAS_NUM_THREADS=1
{ for a in base rev; do for k in "pec 60,240" "diel 60,240" "recip insert 1" "recip nestle .5" "recip foil 1" "recip sliver 1" "recip blades 1"; do echo "$a $k"; done; done; } | xargs -P3 -L1 sh -c 'a=$0; GHOST_ROOT=$PWD/$a timeout 600 ./venv/bin/python phys.py "$@" 2>/dev/null | tail -1' > phys-60.txt
