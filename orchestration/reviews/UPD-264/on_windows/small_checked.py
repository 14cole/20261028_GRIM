from start import run
run(*[('small_fasteners.py', f'only={name}', 'GHZ=10') for name in ('dry gap 0.003 wide, 0.03 deep;dimple 0.002 deep', 'dry gap 0.012 wide, 0.06 deep;gap 0.003 wide, 0.03 deep, full of resin',
     'coated head, bond line 0.005 wide', 'coating over a dry gap 0.012 wide, 0.06 deep')])
