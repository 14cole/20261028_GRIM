from campaign import *
for k,order in [('wideember_8.2_2',('old','new')),('wideinsert_16_2.5',('new','old'))]:
    for a in order:run(Path('scaling')/k,k,a,'time'+a,backend='automatic')
