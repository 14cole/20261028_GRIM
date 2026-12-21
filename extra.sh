set -eu
while read -r key; do
    for spec in "compressed base stock0" "auto base autobase" "auto radial autoradial" "compressed radial compressedradial" "reference base referencebase"; do
        echo "$key $spec"
        "$P" -B run.py "$key" $spec
    done
done < <(awk -v lane="$1" 'NR%2==lane' extras)
