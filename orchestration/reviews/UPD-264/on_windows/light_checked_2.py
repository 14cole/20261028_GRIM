from start import run
ONE = ('fastener_exact.py', 'weak', 'check', 'accept', 'both')
run((*ONE, 'only=7'), (*ONE, 'only=8'), (*ONE, 'only=2'), (*ONE, 'only=3'))
