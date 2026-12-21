set -eu
source src/env.sh "$BASE"
bash src/repeat.sh
audit(){
  export CAPTURE=$(mktemp -d)
  test ! -e "raw/$2-audit.json"
  "$P" -B src/capture.py "$1" "$2-audit" "$3" "$4" auto 4 trial="$5"
  "$P" -B src/validate.py "$2"
}
audit magnet roomy 1,2,3,4,5,6,7,8,9,10 6 pad
audit magnet tight 1,2,3,4,5,6,7,8,9,10 4.3 trim
audit pair pair 1,3,5,7,8 6 pad
audit ibc ibc 1,2,3,4,5,6 6 pad
