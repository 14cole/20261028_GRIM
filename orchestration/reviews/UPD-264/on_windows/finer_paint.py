from start import run
ONE = ('fastener_exact.py', 'weak', 'accept', 'both')
run((*ONE, 'only=2', 'N=-20'), (*ONE, 'only=3', 'N=-20'), (*ONE, 'only=2', 'N=-30'), (*ONE, 'only=3', 'N=-30'))
