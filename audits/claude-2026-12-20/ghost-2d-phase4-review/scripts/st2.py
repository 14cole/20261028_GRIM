"""Repeat one stress case with the validation-row stream fixed (secrets.randbits replaced) so the two trees see identical checks.
usage: st2.py TREE CASE OUT.json SEED   (thin wrapper around st.py)"""
import sys, os, secrets
seed = int(sys.argv[4]); secrets.randbits = lambda k: seed
sys.argv = sys.argv[:4]
exec(compile(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'st.py')).read(), 'st.py', 'exec'))
