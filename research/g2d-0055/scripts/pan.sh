# pan.sh ARM CORE case...
arm=$1; core=$2; shift 2
for c in "$@"; do GHOST_ROOT=$PWD/$arm taskset -c $core timeout 100 ./venv/bin/python sum.py compressed $c > pan-$arm-$c.txt 2>&1; tail -1 pan-$arm-$c.txt | python3 -c "
import sys,json
l=sys.stdin.read()
try:
  d=json.loads(l);o=[v for k,v in d.items() if k.startswith('op')];n=d.get('nest') or {}
  print('$arm',d['case'],d['N'],d['wall'],'MB',d['peak'],'asm',d['st'].get('hmatrix_assembly'),'b/c',d['st'].get('nested_bases'),d['st'].get('nested_couplings'),'MiB',[x['MiB'] for x in o],'serr',[x['serr'] for x in o],'sk',n.get('mean_skeleton'),d['be'])
except Exception as e: print('$arm','$c','FAIL',l[-300:])"; done
