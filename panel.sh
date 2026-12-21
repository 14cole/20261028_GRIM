set -eu
while read -r key;do
    d=work/check/$key
    mkdir -p "$d"
    for label in autobase autoradial compressedradial referencebase;do
        method=base
        if [[ $label == *radial ]];then method=radial;fi
        mode=${label%$method}
        "$P" -B run.py "$key" "$mode" "$method" "$label" >"$d/$label.log" 2>&1 || { echo ERROR "$key" "$label";tail -10 "$d/$label.log"; exit 1; }
        echo "$key" "$(tail -1 "$d/$label.log")"
    done
done < <(awk -v lane="$1" 'NR%4==lane' plan)
