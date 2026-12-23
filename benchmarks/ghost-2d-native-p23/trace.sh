set -eu
for key in p3_magnet p2_offset p3_fin insert;do
 for arm in stock rc;do
    d=data/trace/$key
    mkdir -p $d
    "$P" q/trace.py "$arm" "$key" 0 "$d" "$arm" compressed 1 3 global > "$d/$arm.calls"
    cat "$d/$arm.calls"
 done
done
