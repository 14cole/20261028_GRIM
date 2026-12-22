"""Compare matched conditions, reverse order, and retain every observation."""
from meter import trial
from campaign import arms,sys
arms['shared']='shared'
if sys.argv[1]=='scale':
    for k in ['wideember_8.2_2','wideinsert_16_2.5']:
        trial('scale',k,'shared',0,backend='automatic')
else:
    i=int(sys.argv[1])
    keys=[['notch','prism','offsetP2','stack'],['shield','gap','insert','extreme'],
          ['bridge','magnet','backed','finP3']][i]
    for j,k in enumerate(keys):
        for r in range(3):
            for a in (['parent','shared'] if (i+j+r)%2 else ['shared','parent']):
                trial('timing',k,a,r)
