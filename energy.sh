set -eu
lane=$1
cpu=$2
cd enhanced
awk -v p="$lane" 'NR%2==p' ../plan | while read -r key;do
    mkdir -p data/"$key"
    taskset -c "$cpu" "$P" -B trial.py "$key" energy 0 data/"$key" energy0
    if ! "$P" -c 'import sys,json
def stats(path):
    x=json.load(open(path))
    return [x[k] for k in ("fields","batches","scene","mesh","seeds","parts","rhs")]
sys.exit(0 if stats("../data/"+sys.argv[1]+"/stock0.json")==stats("data/"+sys.argv[1]+"/energy0.json") else 1)' "$key";then
        taskset -c "$cpu" "$P" -B trial.py "$key" dense 0 data/"$key" dense0
    fi
done
