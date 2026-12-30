from start import run
ONE = 'fastener_exact.py'
run((ONE, 'half'), (ONE, 'coated'), (ONE, 'weak', 'only=0,1,4'), (ONE, 'weak', 'only=2,3', 'accept'), (ONE, 'guided'))
