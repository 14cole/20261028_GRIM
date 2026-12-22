set -eu
for pair in 'fansmall light' 'smallcards light' 'extreme scoped' 'stack scoped';do
    set -- $pair
    "$P" run.py "$1" "$2" wide 0 4
    "$P" run.py "$1" dense wideref
done
