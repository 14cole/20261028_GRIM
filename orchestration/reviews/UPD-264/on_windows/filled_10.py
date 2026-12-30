from start import run
run(('small_fasteners.py', 'only=gap 0.003 wide, 0.03 deep, full of resin', 'GHZ=10', 'EPS=1'),
    ('small_fasteners.py', 'only=gap 0.012 wide, 0.06 deep, full of resin', 'GHZ=10', 'EPS=1'),
    ('small_fasteners.py', 'only=gap 0.003 wide, 0.03 deep, full of resin', 'GHZ=10', 'EPS=3-0.05j'),
    ('small_fasteners.py', 'only=gap 0.012 wide, 0.06 deep, full of resin', 'GHZ=10', 'EPS=3-0.05j'),
    ('small_fasteners.py', 'only=dry gap 0.003 wide, 0.03 deep', 'GHZ=10'),
    ('small_fasteners.py', 'only=dry gap 0.012 wide, 0.06 deep', 'GHZ=10'))
