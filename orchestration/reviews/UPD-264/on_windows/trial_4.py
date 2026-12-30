from start import run
gaps = 'dry gap 0.012 wide, 0.06 deep;dry gap 0.003 wide, 0.03 deep', 'gap 0.012 wide, 0.06 deep, full of resin;gap 0.003 wide, 0.03 deep, full of resin'
run(*[('small_fasteners.py', f'only={names}', f'GHZ={ghz}') for ghz in (10, 5, 3, 1) for names in gaps], ('small_fasteners.py', 'only=dimple 0.002 deep;head 0.001 proud;dry gap 0.003 wide, 0.003 deep', 'GHZ=10'))
