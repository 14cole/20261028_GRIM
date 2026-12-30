from start import run
ONE = ('small_fasteners.py', 'only=gap 0.003 wide, 0.03 deep, full of resin', 'GHZ=10', 'single')
run((*ONE, 'N=-40', 'fine'), (*ONE, 'N=0'), (*ONE, 'N=0', 'fine'), (*ONE, 'N=-40'))
