# pairs 2 and 3 of the seven frozen cases; pair 1 stands, the first attempt at 2 and 3 never reached the solver (p7.sh bug)
cd "$(dirname "$0")"; while pgrep -f "^bash b2.sh" >/dev/null; do sleep 5; done
REPS="2 3" bash p7.sh seven.jsonl base rev "insert 16 2.5" "loose 14 2.5" "strips 22 4" "foil 14 1" "whorl 17 2.5" "ember 8.2 2" "nestle 11 2.5"
