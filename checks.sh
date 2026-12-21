set -eu
for key in shield15 magnetic cards skew3750;do
    for arm in base radial direct;do
        taskset -c 1 "$P" -B controls.py "$key" "$arm"
    done
done
mkdir -p ../pilot/local
for k in 0 1;do taskset -c 1 "$P" -B ../pilot/physical.py "$k";done
