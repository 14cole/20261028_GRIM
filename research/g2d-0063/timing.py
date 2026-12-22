from campaign import panel,run,Path
import sys
# one CPU per lane, 3 arms each in first, middle, last position once.
lanes=[['notch','magnet','offset','bridge'],['fin','prism','islands','loose'],
       ['shield','strips','backed','gap'],['lip','ramp','foil','insert']]
assert sorted(sum(lanes,[]))==sorted(panel)
for k in lanes[int(sys.argv[1])]:
    variants=['stock','old','new']
    if panel.index(k)%2: variants.reverse()
    for i in range(3):
        for a in variants:
            run(Path('times')/k,k,a,f'time{i}{a}')
        variants=variants[1:]+variants[:1]
# Two-arm high-contrast transfers. No reused audit fields.
k=['extreme','cyl768','xfer_skew','xfer_p2'][int(sys.argv[1])]
for i in range(3):
    for a in (['new','old'] if (int(sys.argv[1])+i)%2 else ['old','new']):
        run(Path('times')/k,k,a,f'time{i}{a}',kit='extra' if k.startswith('xfer') else 'base')
