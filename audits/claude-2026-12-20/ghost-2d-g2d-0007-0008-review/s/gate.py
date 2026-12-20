import sys,os,json
sys.argv=[sys.argv[0],sys.argv[1],sys.argv[2],'case=ecc','threads=3']
src=open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ecc.py')).read().replace("    for ch in ('VV', 'HH'):", "    print(json.dumps(g, default=str)[:1500])\n    for ch in ('VV', 'HH'):",1)
exec(compile(src,'ecc.py','exec'))
