set -eu
for key in "$@";do
    while ! test -s work/check/"$key"/referencebase.json;do sleep 2; done
    for job in wbase wradial checkw;do
        "$P" -B weight.py "$key" "$job"
    done
done
