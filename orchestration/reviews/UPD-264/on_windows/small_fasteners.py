from start import run
names = ('dry gap 0.012 wide, 0.06 deep;dry gap 0.003 wide, 0.03 deep', 'dry gap 0.003 wide, 0.003 deep;dimple 0.002 deep;head 0.001 proud', 'gap 0.003 wide, 0.03 deep, full of resin;coated head, bond line 0.005 wide',
         'coated head, dry slit 0.005 wide through the coating;coating over a dry gap 0.012 wide, 0.06 deep;coating over a flush head without a gap, 5% thicker there')
run(*[('small_fasteners.py', f'only={name}', 'GHZ=10', 'single') for name in names])
